---
slug: "linux-network-diagnostics-packet-analysis"
date: 2026-10-29T10:51:09+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "通信が遅いとき、パケットを保存する前に見る三つの値"
description: "通信が遅いという報告を受けたら、まず調査対象の時刻、サーバー、インターフェースを固定します。通信本文を記録せずに確認できる項目があります。"
tags: ["Linux", "TCP", "Networking", "Latency"]
lastmod: 2026-12-19T18:15:00+09:00
---

通信が遅いという報告を受けたら、まず調査対象の時刻、サーバー、インターフェースを固定します。通信本文を記録せずに確認できる項目があります。

## Linux で障害の前後を比較する

iproute2 がある対象ホストで、平常時と遅延時に同じコマンドを使います。コンテナ内とホスト側の値は別々に扱います。

```bash
ip -s link show
ss -s
ss -ltn
```

## 累積値を差分に変える

例として受信 dropped が 120 から 125 になったら、区間内の増加は 5 です。再起動やインターフェース再作成で値が戻った場合、その区間は比較から外します。

同じ時間のパケット数も記録します。増加だけで特定のアプリの通信が失われたとは断定できません。ss -s の集計と待受ポートの有無を合わせて見ます。

待受が消えていればサービスの起動履歴へ、待受があり接続後だけ遅ければアプリの処理時間へ進みます。端末の時計がずれていれば、先に時刻差を補正します。

参考資料 · [man7.org](https://man7.org/linux/man-pages/man8/ss.8.html)

関連記事 · [ping は通るのに HTTPS が遅い。curl の時間を引き算する](/p/ping-ok-tcp-connection-failed-troubleshooting/)
