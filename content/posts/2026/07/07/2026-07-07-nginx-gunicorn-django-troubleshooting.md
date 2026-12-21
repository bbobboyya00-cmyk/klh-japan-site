---
slug: "nginx-gunicorn-django-troubleshooting"
date: 2026-07-07T10:33:05+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Django の 502 を調べる。NGINX と Gunicorn は同じ場所を見ているか"
description: "Django の設定を変更する前に、NGINX が接続するポートやソケットが実際に存在するか確認します。"
tags: ["Python", "NGINX", "Reverse-Proxy", "HTTP", "Process"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/django/", "/tags/django/page/1/", "/tags/gunicorn/", "/tags/gunicorn/page/1/"]
---

Django の設定を変更する前に、NGINX が接続するポートやソケットが実際に存在するか確認します。

## 待受の種類を確認する

同じホストで systemd を使用する例です。サービス名は実際のユニットに合わせます。管理権限がある環境で設定構文を確認します。

```bash
sudo nginx -t
systemctl is-active gunicorn
ss -ltn
ss -lx
```

## エラーログの内容で次を決める

Connection refused なら接続先の IP とポートを TCP の一覧と照合します。別コンテナの場合は localhost がどちらを指すかにも注意します。

Unix ソケットで No such file が出る場合はパスを、Permission denied なら親ディレクトリの検索権限とソケットのグループを調べます。ホーム全体の権限を緩めないようにします。

接続後にアプリが 500 を返す場合は、同じ時刻のアプリログを確認します。開発サーバーやデバッグ画面を外部公開して調べる必要はありません。

参考資料 · [docs.djangoproject.com](https://docs.djangoproject.com/en/stable/howto/deployment/checklist/)

関連記事 · [Kong に届くパスは /items と /api/items のどちらか](/p/ubuntu-nginx-kong-reverse-proxy/)
