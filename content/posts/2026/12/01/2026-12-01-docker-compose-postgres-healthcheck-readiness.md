---
title: "Docker Compose v2におけるpg_isreadyとhealthcheckを用いたDB起動制御"
slug: "docker-compose-postgres-healthcheck-readiness"
date: 2026-12-01T10:24:24+09:00
draft: false
image: ""
description: "Docker Compose環境でDBコンテナの起動直後にアプリが接続拒否(ECONNREFUSED)を起こす課題を、pg_isreadyとdepends_onのservice_healthy条件で解決する構造を解説します。"
categories: ["DevOps Logistics"]
tags: ["docker compose healthcheck"]
author: "K-Life Hack"
---

マルチコンテナ構成をDocker Composeで運用する際、単純な依存関係の定義だけではデータベースのコールドスタート時にアプリケーション側で`ECONNREFUSED`や接続タイムアウトが頻発する問題に直面します。コンテナエンジンがプロセスを起動してステートが`running`に遷移した時点と、内部のPostgreSQLなどのデータベースエンジンがTCPソケットをオープンして接続を受理できる準備が整った時点には明確なタイムラグが存在します。本稿では、プロセスの起動順序制御とサービスレベルの利用可能状態の検出を分離し、起動時のソケット接続拒否を排除するための設定設計について解説します。

## `depends_on`の簡易構文における限界

従来から使われてきた配列形式の`depends_on`宣言は、コンテナプロセスの生成順序のみを制御します。

```yaml
# プロセスの起動順序のみを制御する形式（サービス準備完了は保証しない）
depends_on:
  - db
```

この設定では、Composeは`db`コンテナのプロセスが開始された直後に`app`コンテナの起動を開始します。しかし、`db`コンテナ内でPostgreSQLがデータファイルの初期化、クラッシュリカバリ、または内部設定のロードを行っている最中である場合、TCPポート5432へのソケット接続は拒否されます。結果として、アプリケーション側は起動に失敗し、クラッシュループに陥ります。

## 依存条件の型とDocker Compose v2での拡張

Docker Compose v2では、`depends_on`に詳細な条件（`condition`）を指定することで、このタイミング問題を解決します。

1. `service_started`: コンテナプロセスが起動した時点で依存関係を満たしたとみなす（従来の配列記述と同等）。
2. `service_healthy`: 依存先サービスで宣言された`healthcheck`が成功（`healthy`状態）に遷移するまで依存元コンテナの起動を待機させる。
3. `service_completed_successfully`: 依存先コンテナが正常終了（終了コード0）するまで待機させる（データ移行やシード処理用のワンショットコンテナ向け）。

DBの準備完了を待つためには、`service_healthy`を利用する必要があります。

## `compose.yaml`における実装明細

以下は、`postgres:18`イメージと`pg_isready`ユーティリティを組み合わせた本番環境仕様の記述例です。Compose変数評価時のエスケープ処理（`$$`）も含めて適切に構造化されています。

```yaml
services:
  db:
    image: postgres:18
    environment:
      POSTGRES_USER: appuser
      POSTGRES_PASSWORD: change-this-password
      POSTGRES_DB: appdb
    volumes:
      - db_data:/var/lib/postgresql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]
      interval: 10s
      timeout: 5s
      retries: 5
      start_period: 30s

  app:
    build: .
    environment:
      DATABASE_HOST: db
      DATABASE_PORT: "5432"
      DATABASE_NAME: appdb
      DATABASE_USER: appuser
      DATABASE_PASSWORD: change-this-password
    depends_on:
      db:
        condition: service_healthy

volumes:
  db_data:
```

### ヘルスチェックパラメータの役割と注意事項

- 🛠️ <b>`pg_isready`</b>: PostgreSQLサーバーがネットワーク接続を受理できるか確認する軽量コマンドです。テーブルの有無やマイグレーションの完了までは検証しない点に注意してください。
- 💡 <b>`$${POSTGRES_USER}`</b>: Compose設定ファイルのパース時にホスト環境変数の置換が行われるのを防ぎ、コンテナ内部のシェルで変数を評価させるために`$$`でエスケープしています。
- 💡 <b>`start_period: 30s`</b>: 初期起動時のディスクIOPS低下やデータ初期化処理を考慮した猶予期間です。この期間内のヘルスチェック失敗はリトライ回数カウントに含まれません。
- ⚠️ <b>破壊的操作の回避</b>: 永続化ボリュームを保持する環境において`docker compose down -v`を実行するとボリュームデータが全消去されるため、運用時は`-v`フラグの付与を厳禁とします。

## 検証手順とレスポンス確認

設定変更後、構文の妥当性を確認した上でコンテナ群をデプロイします。

### 構文検証と起動

```bash
docker compose config -q
docker compose up -d
```

### ステータス遷移の監視ログ

`docker compose ps`を実行した際のステータス遷移パターンは以下のようになります。

```text
NAME            IMAGE         COMMAND                  SERVICE   CREATED         STATUS                    PORTS
project-db-1    postgres:18   "docker-entrypoint.s…"   db        5 seconds ago   Up 4 seconds (starting)   5432/tcp
```

pg_isready`のチェックが通過すると、ステータスが`healthy`に変わり、即座に`app`コンテナの作成と起動が開始されます。

```text
NAME            IMAGE         COMMAND                  SERVICE   CREATED          STATUS                    PORTS
project-db-1    postgres:18   "docker-entrypoint.s…"   db        20 seconds ago   Up 19 seconds (healthy)   5432/tcp
project-app-1   project-app   "docker-entrypoint.s…"   app       1 second ago     Up 1 second               8080/tcp
```

## Troubleshooting

### 1. DBが`unhealthy`に固まりアプリが起動しない場合

ヘルスチェックログを確認するため、詳細な内部状態をJSON形式で取得します。

Linux / macOS:

```bash
docker inspect --format '{{json .State.Health}}' $(docker compose ps -q db)
```

PowerShell:

```powershell
$id = docker compose ps -q db
docker inspect --format '{{json .State.Health}}' $id
```

出力結果に含まれる`Log`配列の`Output`や`ExitCode`を調べることで、`POSTGRES_USER`の不一致やパスワード設定、ソケットのバインド問題の原因を特定できます。

### 2. DBは`healthy`だがアプリ側で名前解決エラーが発生する場合

アプリ側の環境変数設定で接続先ホスト名が`localhost`に設定されているケースが一般的です。コンテナ間通信では、Compose内のサービス名（上記例では`db`）をDNS名として指定する必要があります。アプリの`DATABASE_HOST`が`localhost`の場合、自分自身のコンテナ内を検索して接続拒否が発生します。

### 3. 起動後のデータベース障害に対する制限事項

⚠️ `condition: service_healthy`は<b>起動時の依存制御専用</b>の機能です。システム起動後にPostgreSQLプロセスがクラッシュした場合、Composeが自動的に`app`コンテナを再起動することはありません。アプリ側には接続再試行（リトライ）ロジックおよびコネクションプールの自動再接続メカニズムを実装してください。

💡 なお、Docker Compose v2.17.0以降では`depends_on`内に`restart: true`を指定することで、明示的なComposeコマンドによるリスタート時に依存関係を連動させることが可能になりましたが、実行時のプロセス異常終了を補正するものではありません。

## Key Takeaways

1. コンテナのステート（`running`）と内部サービスの稼働準備（`ready`）は厳密に区別して運用設計を行う必要があります。
2. `pg_isready`を用いたヘルスチェックと`condition: service_healthy`の組み合わせにより、起動時の接続エラー（`ECONNREFUSED`）を確実に防御できます。
3. ヘルスチェックは起動ゲートとして機能するため、本番稼働中のソケット切断に対してはアプリケーションコード側の再接続処理を並行して実装する必要があります。