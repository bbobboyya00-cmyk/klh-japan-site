---
slug: "helm-kubernetes-prometheus-grafana-observability"
date: 2026-07-27T10:09:04+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Helm で監視を導入したのに Grafana のグラフが空のとき"
description: "監視基盤が動いていても、目的のサービスを収集しているとは限りません。1 本の系列がどこで途切れたかを調べます。"
tags: ["Helm", "Kubernetes", "Prometheus", "Monitoring"]
lastmod: 2026-12-19T18:15:00+09:00
---

監視基盤が動いていても、目的のサービスを収集しているとは限りません。1 本の系列がどこで途切れたかを調べます。

## リリースと監視対象の場所を分ける

監視基盤を monitoring、対象を demo の api とした例です。実際の名前に置き換えます。

```bash
helm list -n monitoring
kubectl -n demo get svc api -o wide
kubectl -n demo get endpointslices -l kubernetes.io/service-name=api
kubectl -n demo get pods --show-labels
```

## 最初に欠けた情報を探す

セレクター付き Service の接続先が空なら、セレクターと Pod ラベル、Ready 状態を確認します。

接続先があるのに Prometheus の対象に現れなければ、監視対象の名前空間と ServiceMonitor の選択条件を確認します。DOWN なら直近の取得エラーを読みます。

Prometheus で値が返るなら、同じ時間範囲で Grafana のデータソースと変数の展開結果を比較します。空欄をゼロに置き換える前に確認してください。

参考資料 · [kubernetes.io](https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/)

関連記事 · [Prometheus が firing なのに通知メールが届かない場合](/p/prometheus-alertmanager-smtp-routing/)
