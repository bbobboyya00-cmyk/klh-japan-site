---
slug: "kubebuilder-crd-controller-implementation"
date: 2026-11-11T11:00:34+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Kubebuilder の Reconcile が更新を繰り返すとき"
description: "希望する台数と現在の台数が同じでも更新が続く場合、更新条件をクラスタの外で切り出してみます。"
tags: ["Python", "Kubernetes", "Configuration"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/kubebuilder/", "/tags/kubebuilder/page/1/"]
---

希望する台数と現在の台数が同じでも更新が続く場合、更新条件をクラスタの外で切り出してみます。

## 制御対象を一つに絞る

Python の例で None は子リソースが存在しない状態です。API の失敗はこの状態に含めません。

```python
def plan(desired, actual):
    if actual is None:
        return "create"
    return "update" if desired != actual else "skip"

for replicas in (None, 1, 3, 3):
    print(replicas, plan(3, replicas))
```

```text
None create
1 update
3 skip
3 skip
```

## 最後の 2 回を見る

どちらも skip です。実装が毎回書き込む場合は、比較対象に時刻や API が付与したメタデータが含まれていないか確認します。

親の spec と子の spec で管理するフィールドだけを対応させます。子の実際の準備状況は status として別に観察します。

実際のコントローラーでは権限不足、競合、削除中のリソースも区別します。同じイベントを二度処理し、2 回目の書き込みが増えないかをテストします。

参考資料 · [book.kubebuilder.io](https://book.kubebuilder.io/cronjob-tutorial/controller-implementation)

関連記事 · [StatefulSet で Pod 名は同じなのにデータが違う場合](/p/k8s-statefulset-architecture-storage/)
