---
title: "Installing the Official Nginx Repository on Ubuntu 24.04 and Configuring a Reverse Proxy for Kong Gateway"
slug: "ubuntu-nginx-kong-reverse-proxy"
date: 2026-12-09T10:26:06+09:00
draft: false
image: ""
description: "Verification procedures for installing the stable version from the official Nginx APT repository on Ubuntu 24.04 LTS, configuring static file serving, and routing /api/ forwarding to Kong Gateway."
categories: ["Linux System Admin"]
tags: ["nginx", "kong-gateway", "ubuntu-24-04", "reverse-proxy", "systemd"]
author: "K-Life Hack"
---

In infrastructure scaling, properly decoupling static content delivery at the edge Web server layer from traffic forwarding to backend APIs is a fundamental requirement in large-scale microservice operations. Package forks provided by standard OS distributions may experience delays in applying security patches and updates to connection pool management features. This article documents the reverse proxy configuration for the <code>/api/</code> context path using Kong Gateway (v3.9.5) as the upstream, along with response verification logs, by installing the stable package from the official <code>nginx.org</code> APT repository on Ubuntu 24.04 LTS (noble).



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

## Phase 1: Repository Registration and Package Verification Installation

To ensure predictability and performance, the official <code>nginx.org</code> APT repository is registered to install the latest stable version instead of standard OS packages.



### 1.1 Installing Dependency Packages and Setting Up the GPG Keyring

Install the utilities required for package retrieval via TLS and signature verification, then obtain the official Nginx GPG key and convert it into a binary keyring.



```bash
sudo apt-get update &gt;/dev/null &amp;&amp; sudo apt-get install -y curl gnupg2 ca-certificates lsb-release &gt;/dev/null 2&gt;&amp;1
curl -s https://nginx.org/keys/nginx_signing.key | gpg --dearmor | sudo tee /usr/share/keyrings/nginx-archive-keyring.gpg &gt;/dev/null
ls -l /usr/share/keyrings/nginx-archive-keyring.gpg

```text

-rw-r--r-- 1 root root 8538 Dec  6 17:10 /usr/share/keyrings/nginx-archive-keyring.gpg

```

### 1.2 APTソースリストへの追加

システムのアコードネーム (<code>noble</code>) を動的に取得し、公式APTソースリストを設定します。

```bash

echo "deb [signed-by=/usr/share/keyrings/nginx-archive-keyring.gpg] https://nginx.org/packages/ubuntu $(lsb_release -cs) nginx" | sudo tee /etc/apt/sources.list.d/nginx.list

```text
deb [signed-by=/usr/share/keyrings/nginx-archive-keyring.gpg] https://nginx.org/packages/ubuntu noble nginx
```

### 1.3 Installation and Version Verification

Update the package index, install Nginx, and verify that the installation source is <code>nginx.org</code>.



```bash
sudo apt-get update &gt;/dev/null &amp;&amp; sudo apt-get install -y nginx 2&gt;&amp;1 | grep -vE "^debconf|dpkg-preconfigure"
nginx -v; apt-cache policy nginx | grep -E "Installed|nginx.org" | head -2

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

```text
nginx: the configuration file /etc/nginx/nginx.conf syntax is ok
nginx: configuration file /etc/nginx/nginx.conf test is successful
```

## Phase 3: Daemon Startup and Verification

### 3.1 Deploying Static Test Files and Enabling the Daemon

Deploy a test HTML file for local delivery, then enable and start the systemd service.



```bash
echo '<!DOCTYPE html>
<title>Test Page</title><h1>Service Active</h1>' | sudo tee /usr/share/nginx/html/index.html &gt;/dev/null
sudo systemctl enable --now nginx 2&gt;&amp;1 | tail -1; systemctl is-active nginx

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

```text
200
<!DOCTYPE html>
<title>Test Page</title><h1>Service Active</h1>
```

Next, issue a request with the <code>/api/</code> prefix to verify that it is proxied to Kong Gateway and that tracing headers are attached.



```bash
curl -s -D - -o /dev/null http://localhost/api/sales/documents | grep -iE '^(server|via|x-trace-id):'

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