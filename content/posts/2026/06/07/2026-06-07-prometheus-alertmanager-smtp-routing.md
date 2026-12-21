---
slug: "prometheus-alertmanager-smtp-routing"
date: 2026-06-07T14:07:56+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Prometheus が firing なのに通知メールが届かない場合"
description: "対象のラベルを一組選び、発火時刻、Alertmanager の受信、グループの待機時間、メール配送を順にたどります。再通知間隔を変える前に初回の経路を確認します。"
tags: ["Prometheus", "Monitoring"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/alertmanager/", "/tags/alertmanager/page/1/", "/tags/smtp-configuration/", "/tags/smtp-configuration/page/1/"]
---

対象のラベルを一組選び、発火時刻、Alertmanager の受信、グループの待機時間、メール配送を順にたどります。再通知間隔を変える前に初回の経路を確認します。

## 1. 評価とルーティングの分離アーキテクチャ

監視パイプラインにおいて、PrometheusとAlertmanagerは以下のように役割を分担します。この分離は、単一責任の原則（Single Responsibility Principle）に基づいています。

| コンポーネント | 役割 | 具体的な処理 | 出力 |
| :--- | :--- | :--- | :--- |
| <b>Prometheus</b> | <b>評価エンジン</b> | `rule_files`で定義されたルールを評価間隔（例: 30秒）ごとに評価する。 | 条件合致時に「firing」状態のアラートを生成し、AlertmanagerへHTTP POSTで送信する。 |
| <b>Alertmanager</b> | <b>ルーティングエンジン</b> | 受信したアラートに対し、グループ化、抑制、サイレンス処理を適用する。 | 外部通知チャネル（Email、Slackなど）へ整理された通知を配信する。 |

<b>分離が必要な理由</b>

1. <b>エンジンの専門化</b>: Prometheusは時系列データベース（TSDB）としての読み書き性能に特化しています。外部ネットワークプロトコル、再試行ロジック、レート制限、状態管理（SMTPやWebhook連携など）を排除することで、コアエンジンの安定性を担保します。
2. <b>高可用性の確保</b>: 複数のPrometheusサーバーから、冗長化されたAlertmanagerクラスターへアラートを集約して送信することが可能になり、通知経路の単一障害点（SPOF）を排除できます。

---

## 2. アラートルールの構成要素と状態遷移

Prometheusにおけるアラートルールは、YAML形式で定義されます。GPUの温度上昇を検知するルールの定義例を以下に示します。

```yaml
- alert: GpuHighTemperature
  expr: gpu_temperature_celsius > 80
  for: 5m
  labels:
    severity: warning
    component: gpu
  annotations:
    summary: "GPU temp on {{ $labels.host }}/{{ $labels.gpu }} = {{ $value }}°C"
    description: |
      GPU {{ $labels.gpu }} on {{ $labels.host }} has been > 80°C for 5 minutes.
      Threshold: 80°C / Critical: 85°C.
      Check: nvidia-smi -q -d TEMPERATURE
```

コアパラメータの機能は以下の通りです。

* <b>`expr`</b>: 評価条件となるPromQL式。この式が結果（時系列データ）を返した場合、アラート条件が満たされたとみなされます。
* <b>`for`</b>: 条件が満たされてから実際にアラートが「firing」状態に移行するまでの待機時間。一時的なスパイクによる誤検知を防ぎます。
* <b>`labels`</b>: アラートに付与されるメタデータ。Alertmanagerでのルーティングやグループ化の基準として使用されます。
* <b>`annotations`</b>: 通知文面に使用されるテンプレート。`{{ $labels.host }}`や`{{ $value }}`などの変数を用いて、動的な情報を埋め込むことが可能です。

アラートの状態遷移ライフサイクルは、`for`パラメータの存在により、以下の3つの状態を遷移します。

```
                  [ expr がデータを返した時 ]
  +------------+  -------------------->  +------------+
  |  inactive  |                         |  pending   |
  +------------+  <--------------------  +------------+
        ^         [ expr の結果が空になった時 ]    |
        |                                      | [ 'for' で指定した時間が経過 ]
        |                                      v
        |                                +------------+
        +--------------------------------|   firing   |
              [ expr の結果が空になった時 ]     +------------+
                (RESOLVED 通知の送信)
```

* <b>`inactive`</b>: 正常状態。PromQLの評価結果が空の状態です。
* <b>`pending`</b>: 異常を検知したものの、`for`で指定した期間を経過していない検証中の状態。この段階では通知は送信されません。
* <b>`firing`</b>: 異常状態が継続し、通知が確定した状態。Alertmanagerへアラートが転送されます。条件が解消されると、自動的に`RESOLVED`通知が送信されます。

---

## 3. アラートストームを抑制する3つの制御機能

大規模な障害が発生した際、大量の通知が同時に送信される「アラートストーム」は、運用担当者の認知負荷を高め、致命的な障害の看過を招きます。Alertmanagerはこれを防ぐために3つの制御機能を提供します。

### ① グループ化 (`group_by`)

類似するアラートを1つの通知に集約します。例えば、同一ホストで複数のコンポーネントが同時に警告を発した場合、個別に通知するのではなく、ホスト単位でまとめて通知します。

```yaml
route:
  group_by: ['alertname', 'severity']
  group_wait: 30s        # 最初のアラート受信後、バッファリングする時間
  group_interval: 5m     # 同一グループ内の新規アラートを通知するまでの間隔
```

### ② 抑制 (`inhibit_rules`)

特定の「トリガーアラート」が既に発生している場合、それに関連する「依存アラート」の通知を抑制します。例えば、ホスト自体がダウンしている場合（`HostDown`）、そのホスト上の個別プロセスやGPUの監視アラートは不要となるため、通知をカットします。

```yaml
inhibit_rules:
  - source_matchers: [alertname="HostDown"]
    target_matchers: [severity=~"warning|info"]
    equal: ['host']
```

`equal`で指定されたラベル（この場合は`host`）が一致する場合にのみ、抑制ルールが適用されます。

### ③ 再送制御 (`repeat_interval`)

未解決のアラートについて、同じ通知を繰り返す間隔を制御します。頻繁な再送を防ぎつつ、未解決のまま放置されるリスクを低減します。

```yaml
route:
  repeat_interval: 4h    # 解決していないアラートの再送間隔
```


## 4. 通知キューから配送記録まで

例として group_wait が 30 秒、発火時刻が 10 時 00 分 00 秒の新しいグループを考えます。10 時 00 分 10 秒にメールがなくても、まだ最初の待機時間内です。その間に解消した短いアラートは通知されない場合があります。

待機後も届かなければ、ラベルに一致した receiver、サイレンス、抑制の順に確認します。配送処理まで進んでいる場合は、SMTP 側の受付記録と応答コードを時刻で照合してください。

TLS の方式とポートは利用中のメールサービスの案内に合わせます。接続を通すために暗号化を無効にせず、テスト用の宛先で 1 件だけ試します。


## 関連資料

- [prometheus.io](https://prometheus.io/docs/alerting/latest/configuration/)
- [Logwatch のレポートが届かない。生成と配送を分けて調べる](/p/logwatch-postfix-log-monitoring-setup/)
