---
slug: "opentelemetry-prometheus-distributed-tracing-setup"
date: 2026-08-20T12:43:36+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "OpenTelemetry でエラーのトレースが見つからないとき"
description: "エラーを残すルールを設定しても、手前ですでに捨てられたデータは復元できません。100 件の架空の要求を使って、判定順序の違いを確認します。"
tags: ["Python", "OpenTelemetry", "Monitoring"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/sampling/", "/tags/sampling/page/1/"]
---

エラーを残すルールを設定しても、手前ですでに捨てられたデータは復元できません。100 件の架空の要求を使って、判定順序の違いを確認します。

## Python で候補集合を比べる

これは SDK の再現ではなく集合の例です。head は早い段階で選んだ集合、tail は全件の結果を知ってからエラーを加えた集合です。

```python
import random
rng = random.Random(12)
traces = list(range(100))
errors = {12, 34, 56, 78}
head = {i for i in traces if rng.random() < .10}
tail = errors | {i for i in head if i not in errors}
print(len(errors & head), len(errors & tail))
print(len((head & errors) | (head - errors)), len(head))
```

```text
0 4
14 14
```

## 2 行の数字を読み分ける

1 行目は残ったエラー件数です。全件にアクセスできる右側では、指定した 4 件を選べます。

2 行目は最初の抽出分をエラーと正常に分けて合流しただけです。件数は元の抽出分から増えません。

実環境では SDK の判定、Collector に届いた件数、判定待ちの時間、エクスポート失敗の順に追います。テスト用 ID で各段階をつなぎ、本文や個人情報は含めません。

## 欠けた ID を確認する

同じスクリプトの末尾に次を追加します。受信件数、受信側で選べたエラー ID、選べなかったエラー ID の順に表示します。

```python
for received in (head, set(traces)):
    kept = errors & received
    print(len(received), sorted(kept), sorted(errors - kept))
```

```text
14 [] [12, 34, 56, 78]
100 [12, 34, 56, 78] []
```

Python 3.12.16 では14件だけを受け取るケースで、対象の4件はすべて到着前に外れていました。100件を渡したケースでは、判定時に同じエラー条件を使っても4件を選べます。

固定した乱数で差を見せるための例です。実際の欠落率を推定する値には使えません。現場で受信前の段階を観測できない場合は、送信側の件数と受信側の件数を同じ期間、同じサービスにそろえてから比較します。

参考資料 · [opentelemetry.io](https://opentelemetry.io/docs/concepts/sampling/)

関連記事 · [生成 AI の呼び出しを本文なしで追跡するには](/p/opentelemetry-genai-semantic-conventions/)
