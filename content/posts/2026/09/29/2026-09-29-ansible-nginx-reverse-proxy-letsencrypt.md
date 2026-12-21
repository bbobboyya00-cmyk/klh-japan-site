---
slug: "ansible-nginx-reverse-proxy-letsencrypt"
date: 2026-09-29T10:18:30+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Ansible で NGINX の初回証明書取得と更新を分ける"
description: "新しいホストでは、まだ存在しない証明書を設定から参照すると起動できません。HTTP の検証経路を先に確認し、取得後に TLS 設定へ切り替えます。"
tags: ["Ansible", "NGINX", "Reverse-Proxy", "Certbot", "TLS"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/letsencrypt/", "/tags/letsencrypt/page/1/"]
---

新しいサーバーで証明書の取得前に `ssl_certificate` を含む設定を有効にすると、証明書がなくて `nginx -t` が失敗し、認証用の HTTP 設定まで反映できない場合があります。逆に更新のたびに HTTP 専用設定へ戻すと、稼働中の HTTPS を止めかねません。

## 初回の分岐を決める

Ansible の管理対象で、証明書と秘密鍵の両方が利用可能かを確認します。どちらか一つしかない場合は処理を止め、リンク先と権限を点検します。すでに HTTPS が動作している場合、パスが違うだけの可能性があるため既存の設定を上書きしません。

新規ホストの HTTP-01 を webroot 方式で行う場合、ポート80の対象 `server` 内に次のような場所を用意します。ここでは Ansible が NGINX の設定を管理し、Certbot には証明書取得だけを任せます。

```nginx
location ^~ /.well-known/acme-challenge/ {
    root /var/www/acme;
    try_files $uri =404;
}
```

## handler を待ったまま認証を始めない

1. `/var/www/acme/.well-known/acme-challenge/probe-73` に検証用の短い文字列を置きます。設定全体を検査してから、対象ホストで必要な再読み込みを完了させます。Ansible の handler を使うなら、認証前に実行するよう順序を確認します。`meta: flush_handlers` は保留中の他の handler も実行します。
2. `example.org` を自分の検証用ドメインに変え、外部から次の URL を確認します。

```bash
curl -sS --max-time 10 -i http://example.org/.well-known/acme-challenge/probe-73
```

期待値は 200 と置いた文字列です。404 ならルートとファイルの位置、別の HTML なら仮想ホストや転送先、301 なら `server` 直下のリダイレクトを調べます。複数の配信先があれば全台を確認し、検証ファイルだけを片付けます。

## 更新時に残すもの

初回はステージング環境で認証を試し、本番証明書の発行後に HTTPS の設定を検査して切り替えます。更新時は認証用の場所を残し、既存のタイマーを利用します。`certbot renew` は対象がない場合も正常終了し得ます。更新成功時の deploy hook で設定検査と再読み込みを行い、外部に出る証明書の期限を照合します。

## 参考資料と次の手順

- [Let’s Encrypt · HTTP-01](https://letsencrypt.org/docs/challenge-types/)
- [Certbot · Renewals](https://eff-certbot.readthedocs.io/en/stable/using.html#renewing-certificates)
- [Ansible · Handlers](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_handlers.html)
- [Ubuntu の Certbot 更新予約を二重に登録しないための確認](/p/ubuntu-letsencrypt-apache-ssl/)
- [EC2 で Certbot が更新したのに古い証明書が表示されるとき](/p/aws-ec2-certbot-ssl-setup/)
