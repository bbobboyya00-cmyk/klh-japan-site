---
slug: "bgp-session-troubleshooting-fsm-analysis"
date: 2026-06-04T14:24:44+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "BGP が Established なのに経路が見えないとき"
description: "隣接関係の成立と経路の採用は別の段階です。目的のプレフィックスを一つ選び、どこまで届いているかを確認します。"
tags: ["Networking"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/bgp/", "/tags/bgp/page/1/", "/tags/routing/", "/tags/routing/page/1/"]
---

隣接関係の成立と経路の採用は別の段階です。目的のプレフィックスを一つ選び、どこまで届いているかを確認します。

## FRRouting で確認する三つの表示

FRR の vtysh で、対象 VRF と IPv4 ユニキャストを確認した上で読みます。大きな表では対象プレフィックスに絞ってください。

```text
show bgp summary
show bgp ipv4 unicast summary
show ip route
```

## 件数だけで結論を出さない

セッションが Active のままなら接続先、送信元、TCP の到達性を調べます。ping への無応答だけでは経路の欠落を証明できません。

Established で受信件数がゼロなら、アドレスファミリーの有効化、相手側の広告、受信ポリシーを順に確認します。

受信済みなら対象経路の next hop と選択状態を調べ、経路表の別プロトコルによる候補と比較します。切り分けのためだけにセッションをリセットする必要はありません。

参考資料 · [docs.frrouting.org](https://docs.frrouting.org/en/latest/bgp.html)

関連記事 · [Transit Gateway を通る通信で戻り経路がないとき](/p/multi-cloud-bgp-transit-gateway/)
