---
slug: "nginx-ssl-offload-apache-mod-remoteip"
date: 2026-10-11T10:07:10+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Apache のログに NGINX の IP しか出ないとき"
description: "接続元と転送されたアドレスを分けて記録します。信頼する中継元を限定し、直接接続した利用者が指定したヘッダーを本人確認に使わないようにします。"
tags: ["NGINX", "Reverse-Proxy", "Apache", "Logging"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/mod_remoteip/", "/tags/mod_remoteip/page/1/"]
---

Apache のログに同じ IP が並ぶとき、まず「接続した相手」と「プロキシが伝えたクライアント」を別の欄に記録します。アクセスが集中したのか、全リクエストで手前のプロキシを数えているのかを区別できます。

## 信頼する相手を1台に限定する

検証用の構成はクライアント、NGINX、Apache 2.4 の順です。NGINX が直接外部接続を受け、Apache への接続はこのプロキシだけに限定済みとします。上流に CDN がある構成や、クライアントにプライベートアドレスを使う構成では同じ前提が成立しません。

以下は設定の抜粋です。`192.0.2.10` は説明用アドレスなので Apache から見た実際のプロキシに置き換えます。書き込み可能な専用のログ保存先を指定してください。

```nginx
# Inside the existing NGINX location
proxy_set_header X-Forwarded-For $remote_addr;
```

```apache
# Inside the Apache virtual host with mod_remoteip loaded
RemoteIPHeader X-Forwarded-For
RemoteIPTrustedProxy 192.0.2.10
LogFormat "peer=%{c}a client=%a status=%>s" peercheck
CustomLog logs/peercheck.log peercheck
```

NGINX ではクライアントが送った同名ヘッダーを上書きします。既存の `proxy_set_header` の継承にも注意し、同じ階層で必要な Host 等の設定を維持します。

## 1件のリクエストで読む2列

設定を反映する前に `nginx -t` と `apachectl configtest` で全体を検査します。検証環境で通常のリクエストを送り、次の例と比較します。

| peer | client | 読み方 |
| --- | --- | --- |
| 192.0.2.10 | 198.51.100.24 | 接続元と転送されたアドレスを区別できている |
| 192.0.2.10 | 192.0.2.10 | ヘッダー、信頼対象、実際の経路を再確認 |
| 想定外の値 | 任意 | まず別の中継や直接接続の有無を確認 |

`%{c}a` は接続相手、`%a` はモジュール処理後のアドレスです。`Require ip` の判定にも影響するため、反映前後でアクセス制御が意図どおりか確認します。検証後は一時ログを外し、個人を特定できる値は共有しません。

## 参考資料と次の手順

- [Apache · mod_remoteip](https://httpd.apache.org/docs/2.4/mod/mod_remoteip.html)
- [NGINX · proxy_set_header](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_set_header)
- [NGINX の転送後に Host が内部名になるとき](/p/nginx-proxy-pass-host-header-preservation/)
- [Rocky Linux で NGINX と Apache が同じポートを使う場合](/p/nginx-reverse-proxy-apache-rocky-linux/)
