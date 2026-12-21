---
slug: "linux-tcp-time-wait-eaddrnotavail-optimization"
date: 2026-07-23T10:11:52+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "TIME_WAIT が多いときに EADDRNOTAVAIL の原因を絞る"
description: "大量の TIME_WAIT を見ても、すぐにカーネル設定を変える必要はありません。まず失敗した操作が bind か connect かを確認します。"
tags: ["Linux", "TCP", "Networking", "Latency"]
lastmod: 2026-12-19T18:15:00+09:00
---

大量の TIME_WAIT を見ても、すぐにカーネル設定を変える必要はありません。まず失敗した操作が bind か connect かを確認します。

## アプリと同じネットワーク名前空間で見る

Linux で概要、接続例、動的ポート範囲、割り当て済みアドレスを読みます。head は表示例を絞る目的です。

```bash
ss -s
ss -tan state time-wait | head
cat /proc/sys/net/ipv4/ip_local_port_range
ip -brief address
```

## 送信元を指定しているか

明示した送信元で bind に失敗したら、そのアドレスが実行環境に割り当てられているかを確認します。ホスト側の IP がコンテナ側にもあるとは限りません。

自動割り当ての connect なら、同じ宛先への新規接続数、接続プールの利用率、失敗時刻を照合します。範囲内のポート数を全通信の一律の上限とは扱えません。

再利用を検討する際は検証環境で同じ要求数を流し、接続作成回数とエラー件数を比較します。待機中のソケット数だけで成否を判断しません。

参考資料 · [man7.org](https://man7.org/linux/man-pages/man7/ip.7.html)

関連記事 · [通信が遅いとき、パケットを保存する前に見る三つの値](/p/linux-network-diagnostics-packet-analysis/)
