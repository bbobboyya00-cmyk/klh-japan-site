---
slug: "ping-ok-tcp-connection-failed-troubleshooting"
date: 2026-10-09T10:46:32+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "ping は通るのに HTTPS が遅い。curl の時間を引き算する"
description: "ping への応答では、ブラウザが名前を解決し、接続し、最初のデータを受け取るまでの時間は分かりません。1 回の HTTPS 要求を区間に分けます。"
tags: ["Linux", "TCP", "HTTP"]
aliases: ["/p/network-protocols-request-lifecycle-analysis/", "/p/network-protocols-request-lifecycle-analysis/", "/p/network-protocols-request-lifecycle-analysis/", "/p/network-protocols-request-lifecycle-analysis/", "/p/network-protocols-request-lifecycle-analysis/"]
lastmod: 2026-12-19T18:15:00+09:00
---

ping への応答では、ブラウザが名前を解決し、接続し、最初のデータを受け取るまでの時間は分かりません。1 回の HTTPS 要求を区間に分けます。

## 応答本文を保存せずに時刻を取る

管理している公開テスト用 URL に置き換えます。プロキシやリダイレクトのない新規接続を想定し、同じ端末から測ります。

```bash
curl -sS -o /dev/null --max-time 10 \
  -w 'dns=%{time_namelookup} tcp=%{time_connect} tls=%{time_appconnect} first=%{time_starttransfer} status=%{http_code}\n' \
  https://example.com/
```

## 例：0.02、0.06、0.15、0.65 秒

各数値は開始時からの累積です。説明用の例では DNS が 0.02 秒、TCP 接続までの追加時間が 0.04 秒、TLS 完了までがさらに 0.09 秒です。

最初の応答まではさらに 0.50 秒あります。この区間には通信時間も含まれるため、サーバーの処理時間そのものとは言えません。アクセスログの処理時間と照合してください。

接続失敗では後続の値がゼロになる場合があります。その場合は引き算をせず、curl のエラーと最後に完了した段階を記録します。

参考資料 · [curl.se](https://curl.se/docs/manpage.html)

関連記事 · [通信が遅いとき、パケットを保存する前に見る三つの値](/p/linux-network-diagnostics-packet-analysis/)
