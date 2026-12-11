---
title: "Nginxで発生するHTTP 413エラーの原因特定とclient_max_body_sizeの階層設計"
slug: "nginx-http-413-body-size-fix"
date: 2026-12-11T10:13:12+09:00
draft: false
image: ""
description: "Nginxリバースプロキシ環境で発生するHTTP 413 Request Entity Too Largeの原因解析と、client_max_body_sizeディレクティブのスコープ別設定、構文テストおよび安全な適用手順を整理します。"
categories: ["Linux System Admin"]
tags: ["nginx", "http-413", "client-max-body-size", "reverse-proxy", "systemctl"]
author: "K-Life Hack"
---

リバースプロキシやAPIゲートウェイとしてNginxを前段に配置したWebインフラストラクチャにおいて、クライアントからのファイルアップロード時に<code>HTTP 413 Request Entity Too Large</code>が返却される障害は頻繁に発生します。この事象はバックエンドのアプリケーションランタイム（Node.js、Python、Go、Javaなど）にリクエストが到達する前の段階で、Nginxのエッジレイヤーによってリクエストボディが検査・破棄されることによって生じます。

インフラ運用の現場において、無差別にグローバル設定の許容量を緩和すると、巨大なHTTP POSTリクエストによるバッファ枯渇やDoS攻撃のリスクを高めることになります。そのため、Nginxのコンテキスト階層（<code>http</code>、<code>server</code>、<code>location</code>）の継承仕様を把握し、最小特権の原則に沿ってエンドポイントごとに適切な閾値を適用する設計が不可欠です。

## HTTP 413発生の内部メカニズム

Nginxは受信したHTTPリクエストのヘッダーおよびストリームを検証する際、<code>ngx_http_core_module</code>に含まれる<code>client_max_body_size</code>ディレクティブの値を参照します。

- <b>デフォルト閾値</b>: 公式ドキュメントの規定通り、初期設定値は<code>1m</code>（1メガバイト）です。
- <b>遮断処理</b>: クライアントが送信した<code>Content-Length</code>ヘッダーの値、またはチャンク転送などで実際に読み込まれたリクエストボディの合計サイズが設定値を超過した瞬間、Nginxはアップストリームへのプロキシ転送を中断し、直ちに<code>HTTP 413</code>ステータスコードを返却します。
- <b>クライアント側での表示不整合</b>: HTTPボディの転送途中でTCP接続の切断やストリームのリセットが行われた場合、ブラウザやクライアントライブラリ側ではHTTPステータスが正しくパースされず、「接続リセット」や「ネットワークエラー」として表面化することがあります。

この挙動により、バックエンド側のログにはリクエストの痕跡すら残らないため、トラブルシューティング時にはまずNginxのアクセスログおよびエラーログを確認する必要があります。

## コンテキスト階層とスコープ設計

<code>client_max_body_size</code>ディレクティブは、<code>http</code>、<code>server</code>、<code>location</code>の各コンテキストブロックで指定可能です。Nginxのコンフィグレーションエンジンは、より内側の狭いスコープで明示された設定を優先して適用します。

システム全体のセキュリティマージンを確保するため、一般的なAPIや静的リクエストを扱う階層では小さな許容量を維持し、ファイルアップロードを担当する特定のURIパスに対してのみ拡張された閾値を付与します。

```nginx
server {
    listen 80;
    server_name api.example.internal;

    # バーチャルホスト全体のデフォルト制限（2メガバイト）
    client_max_body_size 2m;

    # 一般的なAPIエンドポイント（2mが継承される）
    location /api/ {
        proxy_pass http://backend_upstream;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    # 大容量アップロード専用エンドポイント（外側のスコープをオーバーライド）
    location /upload/ {
        client_max_body_size 20m;

        proxy_pass http://storage_upstream;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

### client_max_body_size 0; のリスク

値を<code>0</code>に設定した場合、リクエストボディのサイズ検証が完全に無効化されます。これにより任意のサイズのペイロードが通過可能になりますが、ディスクバッファ（<code>client_body_temp_path</code>）の肥大化やディスク空き容量の急激な枯渇、アップストリームのスレッド枯渇を招く恐れがあります。ストリーミング処理基盤等で前段・後段のレートリミットが厳密に設計されている場合を除き、原則として<code>0</code>の指定は避けるべきです。

## Troubleshooting

設定変更作業および運用検証時には、以下のステップで設定の整合性を検証します。

### 1. 構文テストとゼロダウンタイムリロード

設定ファイルを直接編集した後は、構文エラーによるプロセスの異常終了を防ぐため、必ず<code>nginx -t</code>を実行した上でリロードを実施します。

```bash
# コンフィグ構文チェック
nginx -t

# プロセスを停止させずに設定を再読み込み
nginx -s reload

# systemd環境の場合
systemctl reload nginx
```

### 2. 動作確認とログの検証

意図したサイズ制限が反映されているか、<code>curl</code>コマンドを用いてサイズ超過リクエストを送信し、ステータスコードを検証します。

```bash
# 制限値を超えるダミーデータを送信して413の返却を確認
curl -s -o /dev/null -w "%{http_code}
" -X POST https://api.example.internal/upload/ --data-binary @oversized_payload.bin
```

正常に検知およびリロードが完了している場合のLinuxターミナルにおける実行ログのプロトコル例は以下の通りです。

```text
# nginx -t
nginx: the configuration file /etc/nginx/nginx.conf syntax is ok
nginx: configuration file /etc/nginx/nginx.conf test is successful

# systemctl reload nginx

# systemctl status nginx
● nginx.service - A high performance web server and a reverse proxy server
     Loaded: loaded (/lib/systemd/system/nginx.service; enabled; vendor preset: enabled)
     Active: active (running) since Thu 2026-12-11 09:12:44 UTC; 2h 15min ago
    Process: 41822 ExecReload=/usr/sbin/nginx -g 'daemon on; master_process on;' -s reload (code=exited, status=0/SUCCESS)
   Main PID: 30125 (nginx)
      Tasks: 3 (limit: 4683)
     Memory: 6.8M
        CPU: 1.412s
     CGroup: /system.slice/nginx.service
             ├─30125 nginx: master process /usr/sbin/nginx -g daemon on; master_process on;
             ├─41823 nginx: worker process
             └─41824 nginx: worker process

# tail -n 1 /var/log/nginx/error.log
2026/12/11 11:28:01 [error] 41823#41823: *1204 client intended to send too large body: 25165824 bytes, client: 192.168.1.10, server: api.example.internal, request: "POST /upload/ HTTP/1.1", host: "api.example.internal"
```

エラーログに出力される<code>client intended to send too large body</code>のメッセージを確認することで、アップストリームの問題ではなくNginxの閾値判定による防御機構が機能したことを特定できます。

## Operational Notes

ファイルアップロードを伴うアーキテクチャでは、クライアント側のエラーハンドリングだけでなく、Nginxとバックエンドアプリケーションの双方で受け入れ可能サイズを一貫して設計することが重要です。Nginx側のみ閾値を拡大し、バックエンドフレームワーク側の最大値（例: マルチパートパーサーの上限）を据え置いた場合、Nginxを通過した後にアプリケーション側から別のエラー（HTTP 400や500番台）が返却される要因となります。両レイヤーの制限値を整合させつつ、最小限のスコープに絞って変更を適用してください。