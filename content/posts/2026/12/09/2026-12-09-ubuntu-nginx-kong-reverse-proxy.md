---
title: "Ubuntu 24.04におけるNginx公式リポジトリの導入とKong Gateway向けリバースプロキシ構築"
slug: "ubuntu-nginx-kong-reverse-proxy"
date: 2026-12-09T10:26:05+09:00
draft: false
lastmod: 2026-12-19T06:00:00+09:00
image: ""
description: "Ubuntu 24.04 LTS環境にてNginx公式APTリポジトリから安定版を導入し、静的ファイル配信とKong Gatewayへの/api/転送ルーティングを構成する検証手順。"
categories: ["Linux System Admin"]
tags: ["nginx", "kong-gateway", "ubuntu-24-04", "reverse-proxy", "systemd"]
author: "K-Life Hack"
---

インフラストラクチャのスケーリングにおいて、エッジWebサーバー層での静的コンテンツ配信とバックエンドAPIへのトラフィック転送を適切に分離することは、大規模なマイクロサービス運用における基本的な要件となります。標準のOSディストリビューションが提供するパッケージフォークでは、セキュリティパッチの適用や接続プール管理機能のアップデートに遅延が生じる場合があります。本稿では、Ubuntu 24.04 LTS (noble) 環境において <code>nginx.org</code> の公式APTリポジトリから安定版パッケージを導入し、Kong Gateway (v3.9.5) をアップストリームとする <code>/api/</code> コンテキストパスのリバースプロキシ構成とレスポンス検証ログを記録します。

```
                      +---------------------------------------+
                      |       Client / Web Browser            |
                      +-------------------+-------------------+
                                          |
                        HTTP Requests (Port 80)
                                          |
                                          v
                      +-------------------+-------------------+
                      |      Web Server: "web-server"         |
                      |          Nginx (Stable)               |
                      +---------+-------------------+---------+
                                |                   |
                 Path: "/"      |                   | Path: "/api/*"
                 (Static Files) |                   | (Reverse Proxy)
                                v                   v
     +--------------------------+----+     +--------+--------------------------+
     | Static Storage Root           |     | Upstream API Gateway              |
     | /usr/share/nginx/html         |     | Host: kong-gw:8000                |
     | (index.html, bundles, assets) |     | (Kong Gateway 3.9.5)              |
     +-------------------------------+     +--------+--------------------------+
                                                    |
                                                    | Internal Microservice Routing
                                                    v
                                           +--------+--------------------------+
                                           | Enterprise WAS / Applications     |
                                           | + OpenTelemetry Tracing           |
                                           +-----------------------------------+
```

## Phase 1: リポジトリの登録とパッケージの検証導入

予測可能性およびパフォーマンスを担保するため、OS標準のパッケージではなく <code>nginx.org</code> の公式APTリポジトリを登録して最新の安定版を導入します。

### 1.1 依存パッケージのインストールとGPGキーリングの設定

TLS経由のパッケージ取得および署名検証に必要なユーティリティを導入し、Nginx公式のGPG鍵を取得してバイナリキーリングに変換します。

```bash
sudo apt-get update &gt;/dev/null &amp;&amp; sudo apt-get install -y curl gnupg2 ca-certificates lsb-release &gt;/dev/null 2&gt;&amp;1
curl -s https://nginx.org/keys/nginx_signing.key | gpg --dearmor | sudo tee /usr/share/keyrings/nginx-archive-keyring.gpg &gt;/dev/null
ls -l /usr/share/keyrings/nginx-archive-keyring.gpg

```

```text
-rw-r--r-- 1 root root 8538 Dec  6 17:10 /usr/share/keyrings/nginx-archive-keyring.gpg
```

### 1.2 APTソースリストへの追加

システムのアコードネーム (<code>noble</code>) を動的に取得し、公式APTソースリストを設定します。

```bash
echo "deb [signed-by=/usr/share/keyrings/nginx-archive-keyring.gpg] https://nginx.org/packages/ubuntu $(lsb_release -cs) nginx" | sudo tee /etc/apt/sources.list.d/nginx.list

```

```text
deb [signed-by=/usr/share/keyrings/nginx-archive-keyring.gpg] https://nginx.org/packages/ubuntu noble nginx
```

### 1.3 インストールとバージョン検証

インデックスを更新した上でNginxをインストールし、導入元ソースが <code>nginx.org</code> であることを確認します。

```bash
sudo apt-get update &gt;/dev/null &amp;&amp; sudo apt-get install -y nginx 2&gt;&amp;1 | grep -vE "^debconf|dpkg-preconfigure"
nginx -v; apt-cache policy nginx | grep -E "Installed|nginx.org" | head -2

```

```text
Setting up nginx (1.30.8-1~noble) ...
Installed: 1.30.8-1~noble
500 https://nginx.org/packages/ubuntu noble/nginx amd64 Packages
nginx version: nginx/1.30.8
```

## Phase 2: リバースプロキシの設定構成

アップストリームのコネクションプーリング、静的アセットのローカル配信、および <code>/api/</code> プレフィックスのルーティングを定義した構成マニフェストを作成します。

### 2.1 設定ファイルの作成

<code>/etc/nginx/conf.d/api-gateway.conf</code> に設定を出力します。

```bash
sudo tee /etc/nginx/conf.d/api-gateway.conf &gt;/dev/null &lt;&lt;'EOF'
upstream api_gateway {
server kong-gw:8000;
keepalive 32;
}

server {
listen 80;
root /usr/share/nginx/html;

location /api/ {
proxy_pass http://api_gateway;
proxy_http_version 1.1;
proxy_set_header Connection "";
proxy_set_header Host $host;
proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
proxy_set_header X-Forwarded-Proto $scheme;
proxy_read_timeout 30s;
}
}
EOF
```

<b>設定ディレクティブの解説:</b>
• <b>upstream api_gateway</b>: Kong Gatewayのエントリポイント (<code>kong-gw:8000</code>) を定義します。スケールアウト時はこのブロックにサーバーノードを追加します。
• <b>keepalive 32</b>: ワーカープロセスごとに最大32個のアイドルコネクションを維持し、TCPハンドシェイクのオーバーヘッドを削減します。
• <b>proxy_http_version 1.1 &amp; proxy_set_header Connection ""</b>: Hop-by-hop ヘッダーをクリアし、アップストリームとのHTTP/1.1持続的接続を有効化します。
• <b>proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for</b>: クライアントの実際のIPアドレスを後続のサービスへ伝搬します。

### 2.2 既存デフォルト設定の削除と構文チェック

80番ポートでのソケット競合を防止するため、デフォルトの <code>default.conf</code> を削除し、設定ファイルの構文テストを実施します。

```bash
sudo rm -f /etc/nginx/conf.d/default.conf
sudo nginx -t

```

```text
nginx: the configuration file /etc/nginx/nginx.conf syntax is ok
nginx: configuration file /etc/nginx/nginx.conf test is successful
```

## Phase 3: デーモン起動と動作検証

### 3.1 静的テストファイルの配置とデーモン有効化

ローカル配信のテスト用HTMLファイルを配置し、systemdサービスを有効化・起動します。

```bash
echo '<!DOCTYPE html>
<title>Test Page</title><h1>Service Active</h1>' | sudo tee /usr/share/nginx/html/index.html &gt;/dev/null
sudo systemctl enable --now nginx 2&gt;&amp;1 | tail -1; systemctl is-active nginx

```

```text
Executing: /usr/lib/systemd/systemd-sysv-install enable nginx
active
```

### 3.2 ルーティング動作検証

ルートパス <code>/</code> に対するリクエストがローカルファイルシステムから <code>200 OK</code> で返却されることを確認します。

```bash
curl -s -o /dev/null -w '%{http_code}
' http://localhost/
curl -s http://localhost/ | head -1

```

```text
200
<!DOCTYPE html>
<title>Test Page</title><h1>Service Active</h1>
```

次に、<code>/api/</code> プレフィックス付きリクエストを発行し、Kong Gatewayへプロキシ転送されてトレーシングヘッダーが付与されていることを検証します。

```bash
curl -s -D - -o /dev/null http://localhost/api/sales/documents | grep -iE '^(server|via|x-trace-id):'

```

```text
Server: nginx/1.30.8
X-Trace-Id: 20261207021034607c049fad832f3f60
Via: 1.1 kong/3.9.5
```

レスポンスに <code>Via: 1.1 kong/3.9.5</code> および <code>X-Trace-Id</code> が含まれていることから、エッジWebサーバーを通過してAPI Gateway層までリクエストが正常に転送されていることが実証されます。

## Troubleshooting

リバースプロキシの導入時および運用時に発生する代表的な障害パターンと対処手順を以下に示します。

### 1. HTTP 502 Bad Gateway の発生

• <b>原因:</b> Nginxワーカーがアップストリームホスト (<code>kong-gw:8000</code>) へのTCPソケット接続を確立できない場合に発出されます。
• <b>確認手順:</b> Nginxのエラーログ <code>/var/log/nginx/error.log</code> を確認します。

```bash
sudo tail -n 20 /var/log/nginx/error.log | grep -E "connect\(\) failed|no live upstreams"
```

• <b>対処法:</b> <code>kong-gw</code> の名前解決（<code>/etc/hosts</code> またはDNS設定）を確認し、対象ポート (8000) でAPI Gatewayプロセスが listen していること、ネットワークACLやファイアウォールでブロックされていないかを調査します。

### 2. HTTP 504 Gateway Timeout の発生

• <b>原因:</b> アップストリームサーバーからの応答が <code>proxy_read_timeout</code>（本構成では30秒）以内に完了しなかった場合に発生します。
• <b>対処法:</b> バックエンド処理のタイムアウト閾値の調整、またはアプリケーション側のデータベースデッドロックやレイテンシ上昇の原因を特定します。必要に応じて <code>proxy_read_timeout</code> ディレクティブの数値を調整します。

### 3. ポート 80 のバインド衝突

• <b>原因:</b> デフォルト設定ファイル <code>default.conf</code> または他サービスがすでに 80 番ポートを占有している場合に発生します。
• <b>確認手順:</b> <code>ss -tulpn | grep :80</code> を実行してポートを占有しているプロセスPIDを特定し、不要な競合設定を排除します。

## Configuration Notes

• <b>ゼロダウンタイム・リロード:</b> 設定変更を反映する際は、サービス停止を回避するため <code>sudo systemctl reload nginx</code> を使用します。既存のインフライトリクエストは旧ワーカーで処理が完了するまで保持されます。
• <b>接続の維持:</b> <code>upstream</code> ブロック内の <code>keepalive 32</code> と <code>proxy_set_header Connection ""</code> の組み合わせにより、リクエストごとのTCPハンドシェイクが省略され、エッジサーバーとAPI Gateway間のネットワークレイテンシが大幅に削減されます。