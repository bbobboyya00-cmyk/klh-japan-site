---
slug: "opentelemetry-genai-semantic-conventions"
date: 2026-11-29T10:45:47+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "生成 AI の呼び出しを本文なしで追跡するには"
description: "再試行で遅くなった要求を一つ選びます。親の処理時間と各試行の時刻を比べ、入力文、応答本文、認証ヘッダーが収集されていないかをテストデータで点検します。"
tags: ["Python", "OpenTelemetry", "Monitoring", "Logging"]
lastmod: 2026-12-19T18:15:00+09:00
---

再試行で遅くなった要求を一つ選びます。親の処理時間と各試行の時刻を比べ、入力文、応答本文、認証ヘッダーが収集されていないかをテストデータで点検します。

> 以下のログと数値は読み方を示す例です。環境ごとに出力は異なります。

## アーキテクチャ概要とテレメトリ統合

OpenTelemetryは、トレース（Traces）、メトリクス（Metrics）、ログ（Logs）の各シグナルを統一されたコンテキスト（Trace ID、Span ID、Resource Attributes）にバインドして収集・処理・転送するフレームワークです。ストレージや可視化層そのものは提供せず、OTLP（OpenTelemetry Protocol）を介してPrometheus、Grafana Tempo、Jaeger、Datadogといった多様なバックエンドへデータを送信します。

```text
+--------------------------------------------------------------------------------------------------+
|                                    OpenTelemetry (OTel) Scope                                    |
|                                                                                                  |
|  [Applications & AI Pipelines]                                                                   |
|          │                                                                                       |
|          ▼                                                                                       |
|   Instrumentation ──────► Collection ──────► Processing / Transformation ──────► Export Pipeline |
|  (Tracing, Metrics, Logs)  (gRPC / HTTP OTLP)  (Batching, Filtering, Sampling)   (Vendor-Neutral) |
|                                                                                         │        |
|                                                                                         ▼        |
|                                                       [Storage & Visualization Backends]         |
|                                                       Prometheus, Jaeger, Grafana Tempo,         |
|                                                       Datadog, Arize Phoenix, Langfuse           |
+--------------------------------------------------------------------------------------------------+
```

コンテキスト伝播にはW3C TraceContext仕様（`traceparent`ヘッダー）が用いられます。これにより、分散配置されたマイクロサービスとLLMオーケストレータを横断する非循環有向グラフ（DAG）構造のスパンツリーが生成されます。

`traceparent = version-traceid-parentid-traceflags`

## 送信前に項目を選ぶ

次は外部サービスに接続しない Python の例です。処理時間だけを集計する想定で、入力文を含む辞書から記録を許可したキーだけを取り出します。

```python
sample = {"operation": "chat", "ms": 420, "attempt": 2, "prompt": "demo"}
allowed = ("operation", "ms", "attempt")
event = {k: sample[k] for k in allowed}
assert "prompt" not in event
print(event)
```

出力には chat、420、2 の三つだけが残ります。これはアプリ内の例で、SDK の自動収集設定は別に確認する必要があります。検証用の固有文字列を入力して、スパン属性、イベント、例外、転送先のログに残らないことを確認してください。

## 再試行の待ち時間を分ける

最初の試行が 300 ミリ秒、次が 420 ミリ秒で、親の処理が 1,000 ミリ秒なら、直列実行では差の 280 ミリ秒が調査対象です。待機や準備の時間を追います。並行処理では区間が重なるため、単純に合計を引けません。

属性名は利用する Semantic Conventions の版と一緒に管理します。この例の ms はローカル変数で標準属性名ではありません。

## 関連資料

- [opentelemetry.io](https://opentelemetry.io/docs/specs/semconv/gen-ai/)
- [OpenTelemetry でエラーのトレースが見つからないとき](/p/opentelemetry-prometheus-distributed-tracing-setup/)
