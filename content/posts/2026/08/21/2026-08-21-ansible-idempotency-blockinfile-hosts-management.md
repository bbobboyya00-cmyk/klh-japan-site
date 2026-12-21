---
slug: "ansible-idempotency-blockinfile-hosts-management"
date: 2026-08-21T10:06:02+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Ansible の blockinfile で同じ行が増える理由"
description: "同じ内容で二度実行し、二度目の変更箇所を見ます。ループ内でマーカーが重複する場合と、マーカー名が実行ごとに変わる場合では起きる問題が異なります。"
tags: ["Ansible", "Configuration"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/blockinfile/", "/tags/blockinfile/page/1/", "/tags/idempotency/", "/tags/idempotency/page/1/"]
---

設定ファイルの末尾に同じブロックが増える場合と、最後のサービスしか残らない場合があります。どちらも追記の問題に見えますが、前者では境界が見つからず、後者では別の項目を同じブロックとして更新しています。

## 同じ入力を2回渡す

空の作業用ディレクトリに `play.yml` を保存します。対象は隣に作る `sample.conf` だけです。管理者権限も実機のインベントリも使いません。

```yaml
- hosts: localhost
  connection: local
  gather_facts: false
  tasks:
    - ansible.builtin.blockinfile:
        path: "{{ playbook_dir }}/sample.conf"
        create: true
        mode: "0600"
        marker: "# {mark} service {{ item }}"
        block: "name={{ item }}"
      loop: [web, worker]
```

```bash
ansible-playbook -i localhost, play.yml
ansible-playbook -i localhost, play.yml
cat sample.conf
```

ansible-core 2.18.6 での結果です。1回目は `changed=1`、2回目は `changed=0` でした。集計はタスク単位なので、1回目に作ったブロックが一つという意味ではありません。

```text
# BEGIN service web
name=web
# END service web
# BEGIN service worker
name=worker
# END service worker
```

## マーカーからサービス名を外したらどうなるか

別の空ディレクトリで `marker: "# {mark} service"` に変えて同じ手順を試しました。2回目も `changed=1` で、ファイルには `name=worker` だけが残りました。毎回 web が worker の場所を書き換え、続いて worker が元に戻すからです。実行前後のファイルを比較するだけでは途中の変更を見逃します。

逆に `{mark}` 自体を外したり、毎回違う日時を入れたりすると、以前の境界を認識できず重複することがあります。

## 既存の重複を直す前に

既存ファイルをコピーし、開始行・終了行とサービス名が一対一か調べます。マーカーの変更だけでは古い行は消えません。コピー上で差分を確認し、管理対象外の手書き行を残したまま2回目に変更がないことを確認します。

## 参考資料と次の手順

- [Ansible · blockinfile marker](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/blockinfile_module.html)
- [Ansible template の validate はどのファイルを検査するか](/p/ansible-template-jinja2-dynamic-config/)
