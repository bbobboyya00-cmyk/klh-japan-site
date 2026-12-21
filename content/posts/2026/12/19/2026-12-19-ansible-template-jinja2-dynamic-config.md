---
slug: "ansible-template-jinja2-dynamic-config"
date: 2026-12-19T10:26:33+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Ansible template の validate はどのファイルを検査するか"
description: "テンプレートを変更した直後に検査が通っても、コマンドが既存の設定を読んでいれば変更分は未確認です。HAProxy の例で引数を追います。"
tags: ["Ansible", "HAProxy", "Configuration"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/jinja2/", "/tags/jinja2/page/1/"]
---

テンプレートを変更した直後に検査が通っても、コマンドが既存の設定を読んでいれば変更分は未確認です。HAProxy の例で引数を追います。

## 検査対象を一時ファイルにする

HAProxy が指定の場所にある検証機で、完全な設定を渡すタスクの抜粋です。実行にはテンプレート、必要な権限、同名のハンドラーが必要です。

```yaml
- name: Validate the complete HAProxy configuration
  ansible.builtin.template:
    src: haproxy.cfg.j2
    dest: /etc/haproxy/haproxy.cfg
    mode: '0640'
    validate: '/usr/sbin/haproxy -c -f %s'
  notify: Reload HAProxy
```

## 失敗と変更なしの違い

%s に入るのは反映前のファイルです。-f の後に本番のパスを固定すると、意図した変更内容を検査できません。

検証環境で無効なディレクティブを含む候補が拒否されるかを確認し、配布先が元のままであることを照合します。有効な同一内容の再実行では changed の有無を見ます。

設定の構文、ハンドラーの成否、実際の応答は別々に確認します。設定の一部分だけを配る場合は、依存ファイルも含めた検査方法を用意します。

## HAProxy を動かさずに拒否と変更なしを再現する

空の作業ディレクトリで `test.yml` を作り、次の Bash コマンドを同じ場所で実行します。`grep` の場所は `command -v grep` で確認してください。1行のファイル専用のテストで、実際の HAProxy 設定の検証には使えません。

```yaml
- hosts: localhost
  connection: local
  gather_facts: false
  tasks:
    - ansible.builtin.template:
        src: mode.j2
        dest: "{{ playbook_dir }}/mode.txt"
        mode: "0600"
        validate: "/usr/bin/grep -qx mode=on %s"
```

```bash
printf 'mode={{ value }}\n' >mode.j2
for value in on off on; do
  if ansible-playbook -i localhost, test.yml -e "value=$value"; then
    echo accepted
  else
    echo rejected
  fi
  cat mode.txt
done
```

ansible-core 2.18.6 で確認した結果です。2回目は検査を意図的に失敗させます。

| 入力 | changed | failed | 保存された内容 |
| --- | --- | --- | --- |
| on | 1 | 0 | mode=on |
| off | 0 | 1 | mode=on |
| on | 0 | 0 | mode=on |

2回目と3回目はどちらも変更0件です。`failed` と実ファイルの両方を見ると、検証拒否と同一内容を区別できます。

参考資料 · [docs.ansible.com](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/template_module.html)

関連記事 · [Ansible の blockinfile で同じ行が増える理由](/p/ansible-idempotency-blockinfile-hosts-management/)
