---
title: "Uptime Kumaを用いたセルフホスト監視基盤のコンテナデプロイと運用検証"
slug: "uptime-kuma-container-deployment-validation"
date: 2026-12-15T10:09:16+09:00
draft: false
lastmod: 2026-12-19T07:35:00+09:00
image: ""
description: "Uptime Kumaを用いた死活監視環境の構築手順を解説。Dockerによる永続化ストレージ設定、ポートマッピング、障害時の自動復帰ポリシー、初期セットアップからログ検証、トラブルシューティングまでを網羅します。"
categories: ["DevOps Logistics"]
tags: ["uptime-kuma", "docker", "synthetic-monitoring", "docker-volume", "port-binding"]
author: "K-Life Hack"
---

分散インフラやマイクロサービスアーキテクチャの運用において、外部公開エンドポイントや内部サービスの停止を検知できない「サイレントダウンタイム」は、SLA/SLOの遵守において深刻なリスクをもたらします。クラウドプロバイダーが提供するマネージド監視サービスは手軽である一方、監視対象エンドポイントの増加に伴うコスト増や、プライベートサブネット内のリソースに対するプローブ配置の難しさが課題となる場合があります。こうした制約のもとで、リソースフットプリントを最小限に抑えつつ、HTTP(s)、TCP、Ping、DNSなどのアクティブな合成ヘルスチェックを迅速に内製化する手段として、Uptime Kumaのセルフホスト導入が有効な選択肢となります。

本稿では、Dockerコンテナを用いたUptime Kuma v2のデプロイメントパイプライン、データ永続化のためのボリューム設計、初期セットアップ手順、および運用時のトラブルシューティング手順を技術的観点からまとめます。

## コンテナデプロイメントパイプライン

Uptime KumaはNode.jsおよびSQLiteをベースに動作する単一バイナリ/コンテナ構造を採用しており、ホストOSに対する依存関係を最小限に抑えた環境分離が可能です。以下に、Docker CLIを用いたデプロイメント手順を示します。

### 1. イメージの取得

公式レジストリよりUptime Kumaのメジャーバージョン2のコンテナイメージをローカルデーモンにプルします。

```bash
docker pull louislam/uptime-kuma:2
```

### 2. コンテナの起動

以下の実行オプションを指定してコンテナを起動します。

```bash
docker run -d \
  --restart=always \
  -p 3001:3001 \
  -v uptime-kuma:/app/data \
  --name uptime-kuma \
  louislam/uptime-kuma:2
```

#### パラメータの仕様解説

* `-d`: バックグラウンドデーモンとしてプロセスを実行し、呼び出し元シェルから制御を分離します。
* `--restart=always`: ホスト再起動時や内部プロセスの予期せぬクラッシュ時、Dockerデーモンがコンテナを自動再起動します。
* `-p 3001:3001`: ホスト側のポート3001をコンテナのポート3001（Node.js webサーバおよびWebSocket通信）にバインドします。
* `-v uptime-kuma:/app/data`: 名前付きボリューム `uptime-kuma` をコンテナ内ディレクトリ `/app/data` にマウントします。内部のSQLiteデータベース（`kuma.db`）や設定ファイルを永続化し、コンテナ更新時のデータ消失を防ぎます。
* `--name uptime-kuma`: Docker名前空間内で一意の識別子を付与し、ライフサイクル制御を容易にします。

## 初期ブートストラップとエンドポイント登録

コンテナ起動完了後、HTTPクライアント経由で初期管理設定を実施します。

1. <b>管理画面へのアクセス</b>  
Webブラウザから以下のURLへアクセスします。

    ```text
    http://localhost:3001
    ```

※リモート環境の場合は、ホストのIPアドレスまたはホスト名に適宜読み替えてください。

2. <b>管理者アカウントの生成</b>  
初期接続時、セットアップウィザードが呼び出されます。管理用のユーザー名およびパスワードを入力し、ルート認証プロファイルを生成します。

3. <b>監視プローブの追加</b>  
ダッシュボード左上の「追加（Add）」より監視設定画面を開きます。Monitor Type（HTTP(s)、TCP Port、Pingなど）、Friendly Name、ターゲットURL/IP、インターバル（秒単位）、リトライ回数、通知インテグレーション（Slack、Discord、Webhook等）を定義し、ヘルスチェックを開始します。

## トラブルシューティング

### 1. ホスト側ポートの競合（EADDRINUSE）

⚠️ ホスト上で既に他のサービスがポート3001を占有している場合、コンテナ起動時に以下のバインドエラーが発生します。

```text
docker: Error response from daemon: driver failed programming external connectivity on endpoint uptime-kuma: Bind for 0.0.0.0:3001 failed: port is already allocated.
```

<b>対応手順:</b> ホスト側でポート3001を使用しているプロセスを特定するか、ホスト公開ポートを変更してコンテナを再実行します。

```bash
# ポートを占有しているプロセスの確認
sudo ss -tulpn | grep :3001

# ホスト側を別ポート（例: 8081）に割り当てて起動する場合
docker run -d \
  --restart=always \
  -p 8081:3001 \
  -v uptime-kuma:/app/data \
  --name uptime-kuma \
  louislam/uptime-kuma:2
```

### 2. マウントディレクトリの書き込み権限不足

⚠️ 名前付きボリュームではなくホストの特定ディレクトリ（例: `-v /opt/uptime-kuma:/app/data`）をバインドマウントした場合、コンテナ内プロセス（UID 1000など）に書き込み権限がないと、SQLiteのオープンに失敗してコンテナが即時終了（CrashLoopBackOff）することがあります。

<b>対応手順:</b> ホスト側ディレクトリの所有権をコンテナ実行ユーザーに合わせるか、名前付きボリューム（`-v uptime-kuma:/app/data`）を利用してDockerデーモンにパーミッション管理を委任します。

```bash
# バインドマウント時のパーミッション修正例
sudo chown -R 1000:1000 /opt/uptime-kuma
```

### 3. WebSocket接続切断によるダッシュボード同期不全

💡 リバースプロキシ（NGINXやTraefikなど）の背後に配置する際、`Upgrade` および `Connection` ヘッダーを転送しない構成になっていると、ダッシュボードのメトリクスがリアルタイム更新されず切断アラートが表示されます。リバースプロキシ側でWebSocketのパススルー設定が正しく記述されているか確認してください。

## 検証コマンドとログ確認

🛠️ コンテナが正常に稼働しているかを確認するための検証プロトコルログ例を以下に示します。

```text
$ docker ps --filter name=uptime-kuma
CONTAINER ID   IMAGE                  COMMAND                  CREATED         STATUS                   PORTS                                       NAMES
4c9a87d0e1b2   louislam/uptime-kuma:2 "/usr/bin/dumb-init …"   2 minutes ago   Up 2 minutes (healthy)   0.0.0.0:3001->3001/tcp, :::3001->3001/tcp   uptime-kuma

$ ss -tulpn | grep 3001
tcp   LISTEN 0      4096         0.0.0.0:3001      0.0.0.0:*    users:(("docker-proxy",pid=14231,fd=4))
tcp   LISTEN 0      4096            [::]:3001         [::]:*    users:(("docker-proxy",pid=14238,fd=4))

$ curl -I http://localhost:3001
HTTP/1.1 200 OK
X-Powered-By: Express
Content-Type: text/html; charset=utf-8
Content-Length: 1042
ETag: W/"412-xxxxx"
Date: Tue, 15 Dec 2026 12:00:00 GMT
Connection: keep-alive
Keep-Alive: timeout=5
```

## 運用上の留意事項

Uptime Kumaは軽量かつスタンドアロンで完結する監視ツールですが、単一インスタンス構成のSQLiteデータベースに依存しているため、監視ターゲット数が数百件を超える場合やプローブ間隔を極端に短く（1秒など）設定した場合は、I/O性能がボトルネックになる可能性があります。運用規模が拡大する場合は、ホストマシンのディスクI/Oレイテンシを監視し、必要に応じて定期的なSQLiteデータベースのVACUUM処理やバックアップ戦略（ボリュームスナップショットなど）を導入することが推奨されます。