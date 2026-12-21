---
title: "Valkey 移行後に中央値は下がったのに、遅いリクエストが増えたら"
slug: "valkey-migration-performance-tuning"
date: 2026-05-23T09:55:55+09:00
draft: false
image: ""
description: "Redis と Valkey を比較する前に、100 件のサンプルで p99 と最大値の違いを確かめます。"
categories: ["Backend Architecture"]
tags: ["Redis", "Latency"]
author: "K-Life Hack"
lastmod: 2026-12-19T17:55:00+09:00
aliases: ["/tags/valkey/", "/tags/valkey/page/1/"]
---

「移行後は半分以上のリクエストが速くなった。それでも遅いという問い合わせが来る」。こんなときは、移行前後で同じ時間帯の応答時間を並べ、遅い側の数件に何が起きたかを調べます。

## 100 件のうち 2 件だけが遅い場合

次の数値は説明用に作ったミリ秒単位のデータです。Python 3 だけで計算できます。Redis や Valkey の実測値ではありません。

```python
from math import ceil
def percentile(values, p):
    ordered = sorted(values)
    return ordered[ceil(p * len(ordered)) - 1]

before = [3] * 100
after = [1] * 98 + [45, 80]
for sample in (before, after):
    print("p50", percentile(sample, .50),
          "p99", percentile(sample, .99), "max", max(sample))
```

```text
p50 3 p99 3 max 3
p50 1 p99 45 max 80
```

小さい順に並べた 99 番目が 45 ミリ秒、最後の 1 件が 80 ミリ秒です。この計算では 80 を 800 に変えても p99 は変わりません。逆に 45 を 1 に変えると p99 は 1 になります。監視画面と計算が合わないときは、補間の有無と集計区間を確認してください。

## 移行前後でそろえる条件

1. キー数、値のサイズ、読み書きの比率を固定し、ヒットとミスを別に集計します。ミス時の DB 待ちを含むアプリの時間も別に記録します。
2. 同じクライアントから、接続数とパイプラインの深さをそろえて測ります。ウォームアップと本計測は分けます。
3. 成功件数だけでなく、タイムアウトと再試行も数えます。遅い要求が途中で打ち切られると、成功分の p99 だけが改善して見えます。

## どこを先に調べるか

アプリ側だけが遅いなら、接続プールの待ち時間とキャッシュミス時の処理を追います。直接測った応答も同時に遅いなら、同じ時刻の負荷と永続化処理の記録を重ねます。時刻の一致だけでは因果関係は決まりません。条件を一つずつ変えて再測定します。

## 参考資料

- [Valkey · Benchmarking tool](https://valkey.io/topics/benchmark/)
