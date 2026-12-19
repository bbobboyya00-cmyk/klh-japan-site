---
slug: "ansible-template-jinja2-dynamic-config"
date: 2026-12-19T10:26:33+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Ansible template の validate はどのファイルを検査するか"
description: "テンプレートを変更した直後に検査が通っても、コマンドが既存の設定を読んでいれば変更分は未確認です。HAProxy の例で引数を追います。"
tags: ["Ansible", "Jinja2", "HAProxy"]
lastmod: 2026-12-19T18:15:00+09:00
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

参考資料 · [docs.ansible.com](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/template_module.html)

関連記事 · [Ansible の blockinfile で同じ行が増える理由](/p/ansible-idempotency-blockinfile-hosts-management/)
