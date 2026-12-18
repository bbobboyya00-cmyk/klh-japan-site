---
title: "OpenTelemetryとGenAIセマンティック規約によるLLMパイプライン可観測性基盤の実装"
slug: "opentelemetry-genai-semantic-conventions"
date: 2026-11-29T10:45:47+09:00
draft: false
lastmod: 2026-12-19T07:35:00+09:00
image: ""
description: "OpenTelemetryのアーキテクチャとGenAI Semantic Conventionsを活用し、LLM/RAGパイプラインの分散トレース、トークン集計、データ秘匿化を実装する技術ノート。"
categories: ["Backend Architecture"]
tags: ["opentelemetry", "openllmetry", "otelcol", "semantic-conventions", "rag"]
author: "K-Life Hack"
---

分散システムやAIエージェント、Retrieval-Augmented Generation（RAG）パイプラインの運用が複雑化するにつれ、ブラックボックス化されたLLM呼び出しのレイテンシ、推論コスト、外部ツール連携の成否を正確に追跡する要求が急激に高まっています。従来型のメトリクス監視や単発のログ出力のみに依存している環境では、非同期処理やマルチターン対話における処理ボトルネックの特定が極めて困難になります。OpenTelemetry（OTel）およびGenAI Semantic Conventionsを採用し、ベンダー非依存なテレメトリ収集とコンテキスト伝播を確立するための技術的設計と実装アプローチを検証します。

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

$$\text{traceparent: } \text{version(00)}-\text{trace\_id(32 hex)}-\text{parent\_span\_id(16 hex)}-\text{trace\_flags(02 hex)}$$

## GenAI Semantic Conventionsの定義仕様

生成AI処理の可観測性を確保するため、OpenTelemetryは`gen_ai.*`名前空間における標準セマンティック規約を定めています。モデル推論、ベクター検索、ツール実行における主要な属性構造は以下の通り分類されます。

| スパン分類 | 標準スパン名 | 必須・主要属性 |
| :--- | :--- | :--- |
| モデル推論 | `chat {model}` | `gen_ai.provider.name`, `gen_ai.request.model`, `gen_ai.response.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.response.finish_reasons` |
| ベクター検索 | `Retrieval` | `gen_ai.data_source.id`, `db.system.name`, `db.collection.name`, `gen_ai.retrieval.documents` |
| ツール・エージェント実行 | `execute_tool {name}` | `gen_ai.tool.name`, `gen_ai.tool.call.id`, `gen_ai.tool.call.arguments`, `gen_ai.tool.call.result`, `gen_ai.conversation.id` |

トークン使用量に関して、`gen_ai.usage.input_tokens`はキャッシュのヒット・ライトを含む入力トークン総数を表すため、プロンプトキャッシュ機能利用時のコスト算出では`gen_ai.client.inference.usage.*`による個別カウンターを識別する必要があります。

## OpenLLMetryを用いたPython実装

OpenLLMetry（`traceloop-sdk`）を利用して、RAGパイプライン全体のトレースを自動および手動で統合するPythonの実装例を示します。

```python
import os
from traceloop.sdk import Traceloop
from traceloop.sdk.decorators import workflow, task, tool
from openai import OpenAI

# OTLPエンドポイントへトレースを送信するSDK初期化
Traceloop.init(
    app_name="rag-agent-service",
    disable_batch=False
)

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

@tool(name="vector_search")
def search_vector_db(query: str) -> list[str]:
    # gen_ai.retrieval仕様に準拠するドキュメント取得処理
    return [
        "OpenTelemetry standardizes metrics, traces, and logs across cloud environments.",
        "OpenLLMetry automates trace generation for modern LLM and AI agent pipelines."
    ]

@task(name="synthesize_prompt")
def construct_prompt(query: str, contexts: list[str]) -> str:
    context_str = "
".join(contexts)
    return f"Context:
{context_str}

Question: {query}
Answer:"

@workflow(name="rag_pipeline")
def run_pipeline(user_query: str) -> str:
    # 1. ナレッジベースのコンテキスト検索
    contexts = search_vector_db(query=user_query)
    
    # 2. プロンプト生成タスク
    prompt = construct_prompt(query=user_query, contexts=contexts)
    
    # 3. LLM推論（自動計装子スパン: chat gpt-4o-mini が生成される）
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2
    )
    answer = response.choices[0].message.content
    return answer

if __name__ == "__main__":
    result = run_pipeline("Explain OpenTelemetry architecture.")
    print(result)
```

実行時には以下のような階層関係を持つトレースツリーがOTLPレシーバーへ送出されます。

```text
[Trace ID: 4bf92f3577b34da6a3ce929d0e0e4736]
└── workflow rag_pipeline [Status: Ok, Duration: 820ms]
    ├── tool vector_search [Status: Ok, Duration: 45ms]
    │   └── gen_ai.data_source.id = "knowledge_embeddings_v2"
    ├── task synthesize_prompt [Status: Ok, Duration: 2ms]
    └── chat gpt-4o-mini [Status: Ok, Duration: 773ms]
        ├── gen_ai.provider.name = "openai"
        ├── gen_ai.request.model = "gpt-4o-mini"
        ├── gen_ai.response.model = "gpt-4o-mini-2024-07-18"
        ├── gen_ai.request.temperature = 0.2
        ├── gen_ai.usage.input_tokens = 245
        ├── gen_ai.usage.output_tokens = 62
        └── gen_ai.response.finish_reasons = ["stop"]
```

## OpenTelemetry Collector設定

アプリケーションから送信されたOTLPトラフィックを受信し、バッチ処理および個人情報・機密情報のマスキング（Redaction）を行って各ストレージへ転送するためのCollector設定です。

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

processors:
  memory_limiter:
    check_interval: 1s
    limit_percentage: 75
    spike_limit_percentage: 20

  batch:
    send_batch_size: 512
    timeout: 5s

  # 機密データ漏洩を防ぐための属性フィルタリング
  attributes/redaction:
    actions:
      - key: gen_ai.tool.call.arguments
        action: hash
      - key: gen_ai.prompt
        action: delete

exporters:
  otlp/tempo:
    endpoint: tempo:4317
    tls:
      insecure: true
  prometheus:
    endpoint: 0.0.0.0:8889

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter, attributes/redaction, batch]
      exporters: [otlp/tempo]
    metrics:
      receivers: [otlp]
      processors: [memory_limiter, batch]
      exporters: [prometheus]
```

## Troubleshooting

### ⚠️ 1. 機密情報（PII）の意図しない送信とコンプライアンス違反

<b>事象:</b> プロンプト文字列やモデルの出力内容、ツール引数に個人情報や認証トークンが含まれた状態でトレースバックエンドに蓄積されるリスクがあります。

<b>原因:</b> SDK側でコンテンツキャプチャが有効化されており、明示的なオプトイン制御がバイパスされていることが原因です。

<b>対策:</b> 運用環境の環境変数にてコンテンツ収集を無効化します。

  ```bash
  export TRACELOOP_TRACE_CONTENT=false
  ```

さらにCollectorのプロセッサで属性マスキングを強制します。

### ⚠️ 2. メトリクスのカーディナリティ爆発によるTSDB枯渇

<b>事象:</b> Prometheus等の時系列データベースでメモリ消費量が急増し、OOMKilledが発生することがあります。

<b>原因:</b> `gen_ai.conversation.id` や `gen_ai.tool.call.id` などの動的識別子をメトリクスのラベル（Dimensions）として付与していることが原因です。

<b>対策:</b> カーディナリティが無制限に増加するユニークIDは、メトリクスラベルではなくトレースのスパン属性（Span Attributes）に限定して格納します。

## 🛠️ 検証手順と稼働確認

Collectorおよびアプリケーションを起動後、OTLPポートの疎通状態とコレクターメトリクスを確認します。

```text
$ ss -tulpn | grep -E '4317|4318|8889'
tcp   LISTEN 0      4096         0.0.0.0:4317       0.0.0.0:*    users:(("otelcol",pid=24152,fd=9))
tcp   LISTEN 0      4096         0.0.0.0:4318       0.0.0.0:*    users:(("otelcol",pid=24152,fd=10))
tcp   LISTEN 0      4096         0.0.0.0:8889       0.0.0.0:*    users:(("otelcol",pid=24152,fd=12))
```

Collector内部の自己監視エンドポイント（デフォルト: `8888`）を叩き、レシーバーとエクスポーターの正常性を確認します。

```text
$ curl -s http://localhost:8888/metrics | grep otelcol_receiver_accepted_spans
# HELP otelcol_receiver_accepted_spans Number of spans successfully pushed into the pipeline. [alpha]
# TYPE otelcol_receiver_accepted_spans counter
otelcol_receiver_accepted_spans{receiver="otlp",transport="grpc"} 4
```

## 💡 Configuration Notes

GenAI Semantic Conventionsはコミュニティロードマップに基づき、独立リポジトリ（`open-telemetry/semantic-conventions-genai`）にて活発に仕様改定が進められています。属性名や型定義の下位互換性に留意し、本番デプロイ時はSDKおよびCollectorパッケージのセマンティックバージョニングを厳密に固定して運用することが求められます。