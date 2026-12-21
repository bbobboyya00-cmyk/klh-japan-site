---
slug: "apache-tomcat-mod-proxy-integration"
date: 2026-09-23T10:20:37+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Apache 経由で Tomcat のログイン後だけ 404 になる場合"
description: "トップ画面が開くのにログイン後だけ失敗するときは、最初の転送と次のリダイレクトを別のリクエストとして追います。"
tags: ["Reverse-Proxy", "Apache", "HTTP"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/tomcat/", "/tags/tomcat/page/1/"]
---

トップ画面が開くのにログイン後だけ失敗するときは、最初の転送と次のリダイレクトを別のリクエストとして追います。

## 転送先を一つの例で確認する

Apache と Tomcat が同じホストで動く例です。設定全体ではなく、二つのパスの対応だけを示します。

```apache
ProxyPass        "/app/" "http://127.0.0.1:8080/service/"
ProxyPassReverse "/app/" "http://127.0.0.1:8080/service/"
```

## ブラウザが次に開いた URL を見る

/app/login は Tomcat の /service/login に対応します。最初から 404 なら、アクセスログで実際に届いたパスとデプロイ先のコンテキストを比較します。

最初が 302 なら、開発者ツールで Location と次のパスを確認します。内部ホストが残る場合は ProxyPassReverse の一致条件を調べます。

HTML 内のリンクやスクリプトが /service/ に戻しているなら、アプリの公開ベース URL を確認します。レスポンスヘッダーの書き換えだけでは本文中のリンクは変わりません。

参考資料 · [httpd.apache.org](https://httpd.apache.org/docs/2.4/mod/mod_proxy.html)

関連記事 · [NGINX の転送後に Host が内部名になるとき](/p/nginx-proxy-pass-host-header-preservation/)
