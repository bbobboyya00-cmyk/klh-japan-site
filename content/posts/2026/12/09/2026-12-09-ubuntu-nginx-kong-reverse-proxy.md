---
slug: "ubuntu-nginx-kong-reverse-proxy"
date: 2026-12-09T10:26:05+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Kong に届くパスは /items と /api/items のどちらか"
description: "NGINX の手前では /api/items なのに、Kong でルートが見つからない。末尾のスラッシュ一つで何が変わるか、転送前後のパスを紙に書いて確認できます。"
tags: ["NGINX", "Reverse-Proxy", "HTTP"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/kong/", "/tags/kong/page/1/"]
---

NGINX の手前では /api/items なのに、Kong でルートが見つからない。末尾のスラッシュ一つで何が変わるか、転送前後のパスを紙に書いて確認できます。

## 同じリクエストを二つの設定で追う

通常の前方一致で、変数や rewrite を使わない場合を考えます。次は比較用の二案です。同じサーバーに両方を書くと同じ location が重複します。

```nginx
location /api/ {
    proxy_pass http://kong:8000/;
}

# Alternative in a separate configuration
location /api/ {
    proxy_pass http://kong:8000;
}
```

## ルートの定義と照合する

上の例には転送先 URI の / があり、一致した /api/ が / に置き換わります。Kong が受け取るパスは /items です。

下の例には URI 部分がなく、元の /api/items が渡ります。Kong 側で /api を条件にするなら、この違いを先に確かめます。

同じリクエスト ID で両方のアクセスログを照合します。Kong がルートを選択済みなら、次はバックエンドに渡ったパスを確認します。404 だけでは、どの層が返したかは分かりません。

参考資料 · [nginx.org](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)

関連記事 · [NGINX の転送後に Host が内部名になるとき](/p/nginx-proxy-pass-host-header-preservation/)
