---
title: "EC2 で Certbot が更新したのに古い証明書が表示されるとき"
slug: "aws-ec2-certbot-ssl-setup"
date: 2026-10-31T10:59:10+09:00
draft: false
image: ""
description: "接続先の証明書と EC2 上のファイルを照合し、更新と配信のどちらで止まったかを調べます。"
categories: ["Linux System Admin"]
tags: ["Certbot", "AWS", "TLS"]
author: "K-Life Hack"
lastmod: 2026-12-19T17:55:00+09:00
aliases: ["/tags/ec2/", "/tags/ec2/page/1/"]
---

更新処理の成功と、利用者が新しい証明書を受け取ったことは別々に確認できます。まず TLS を終端する場所を図に書き出します。ブラウザと EC2 の間にロードバランサーがあれば、利用者が見る証明書はそちらで管理されているかもしれません。

## 外から見える証明書を記録する

Bash と OpenSSL を使います。example.com は管理しているホスト名に置き換えます。接続先にホスト名を伝えるために -servername も指定します。

```bash
host=example.com
set -o pipefail
openssl s_client -connect "${host}:443" -servername "$host" </dev/null 2>/dev/null |
  openssl x509 -noout -subject -issuer -dates -fingerprint -sha256
```

notAfter は有効期限です。同じドメインに対する再発行でも証明書は変わるため、比較には SHA-256 の指紋も使います。出力が空なら 2>/dev/null を外して接続エラーを確認します。このコマンドは証明書の観察用で、信頼性の検証を完了するものではありません。

## EC2 上のファイルと比較する

管理権限のある端末で certbot certificates を実行し、対象の Certificate Path を確認します。次の例ではパスを実際の出力に合わせます。秘密鍵は使いません。

```bash
openssl x509 -in /etc/letsencrypt/live/example.com/fullchain.pem -noout -dates -fingerprint -sha256
```

- 両方とも古い場合は、対象ドメインの更新ログを確認します。HTTP-01 を使う場合は、外部からポート 80 の検証用パスに到達できるかも調べます。
- ファイルだけが新しい場合は、TLS 終端の位置、Web サーバーが参照するパス、設定の再読み込み結果の順に確認します。
- 接続ごとに指紋が違う場合は、複数の配信先や証明書の種類を確認します。異なる指紋だけでは配信障害と断定できません。

変更後は同じホスト名と接続条件で再確認し、時刻、配信先、有効期限を記録します。

## 参考資料

- [Let's Encrypt · Challenge types](https://letsencrypt.org/docs/challenge-types/)
- [Certbot · User guide](https://eff-certbot.readthedocs.io/en/stable/using.html)
