---
slug: "linux-firewall-management-implementation-note"
date: 2026-06-06T18:07:48+09:00
draft: false
aliases: ["/p/linux-firewall-management-systems-analysis/", "/tags/firewall/", "/tags/firewall/page/1/"]
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "firewalld の設定が再起動後に変わる。実行時と永続設定の比較"
description: "昨日は利用できたサービスが再起動後に使えない場合、設定を変更する前に対象のゾーンと二つの設定を比較します。"
tags: ["Linux", "Networking", "Access-Control"]
lastmod: 2026-12-19T18:15:00+09:00
---

昨日は利用できたサービスが再起動後に使えない場合、設定を変更する前に対象のゾーンと二つの設定を比較します。

## 対象のインターフェースから始める

firewalld を使う Linux が対象です。public は例なので、2 行目で確認した該当ゾーンに置き換えます。

```bash
firewall-cmd --state
firewall-cmd --get-active-zones
firewall-cmd --zone=public --list-all
firewall-cmd --permanent --zone=public --list-all
```

## どちらに定義があるか

通常の表示だけにある項目は実行時だけの変更かもしれません。永続側だけなら、現時点では反映されていない可能性があります。

両方に記載があっても、接続元に応じたゾーンの選択やサービス定義の内容を確認します。ポート欄だけで判断するとサービス名による許可を見落とします。

UFW 管理の端末では ufw status verbose から始めます。複数の管理ツールを同時に変更せず、遠隔接続中の再読み込みは復旧経路の確認後に計画します。

参考資料 · [firewalld.org](https://firewalld.org/documentation/man-pages/firewall-cmd.html)

関連記事 · [AWS の通信制御と Cisco ACL で戻りの通信を追う](/p/acl-packet-filtering-mechanics-cisco-aws/)
