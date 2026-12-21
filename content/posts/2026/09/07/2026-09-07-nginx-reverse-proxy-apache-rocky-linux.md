---
slug: "nginx-reverse-proxy-apache-rocky-linux"
date: 2026-09-07T10:03:58+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Rocky Linux で NGINX と Apache が同じポートを使う場合"
description: "最初に待受アドレスとポートの組を記録します。外部からの入口と同じホスト内の転送先を分け、Apache を直接公開する必要があるか確認します。"
tags: ["NGINX", "Apache"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/httpd/", "/tags/httpd/page/1/", "/tags/rocky-linux-9/", "/tags/rocky-linux-9/page/1/"]
---

最初に待受アドレスとポートの組を記録します。外部からの入口と同じホスト内の転送先を分け、Apache を直接公開する必要があるか確認します。

> 以下のログと数値は読み方を示す例です。環境ごとに出力は異なります。

本稿では、Rocky Linux 9環境を対象に、既存のApache HTTP Server（httpd）をバックエンド（ポート8080）へ移行し、フロントエンドにNginx（ポート80）をリバースプロキシとして導入・連携するアーキテクチャの構築手順および運用時の注意点を整理します。

```
                  +----------------------------------------------+
                  |               Rocky Linux 9                  |
                  |                                              |
[ Client ] ------>| [ Port 80: Nginx ]                           |
 (Browser)   HTTP |        |                                     |
                  |        | proxy_pass (Internal Forwarding)    |
                  |        v                                     |
                  | [ Port 8080: Apache HTTP Server ]            |
                  |        |                                     |
                  |        +--> VirtualHost: site-a.example.com          |
                  +----------------------------------------------+
```

---

## 1. Apache ポート移行（TCP 80 -&gt; 8080）

デフォルト状態でNginxとApacheを同一OSインスタンス上で稼働させる場合、標準HTTPポート（TCP 80）のバインド競合（`EADDRINUSE: Address already in use`）が発生します。外部トラフィックをNginxで終端するため、Apache側のリッスンポートを8080へ変更します。

### 1.1 グローバルリッスン設定の変更

Apacheのメイン設定ファイル `/etc/httpd/conf/httpd.conf` を編集します。

```apache
# /etc/httpd/conf/httpd.conf

# 変更前: Listen 80
Listen 127.0.0.1:8080
```

### 1.2 バーチャルホスト設定の同期

既存のVirtualHost定義（例: `/etc/httpd/conf.d/site-a.conf`）もポート8080を明示的に指定するように更新します。

```apache
# /etc/httpd/conf.d/site-a.conf
<VirtualHost 127.0.0.1:8080>
    ServerName site-a.example.com
    ServerAlias www.site-a.example.com
    DocumentRoot /var/www/site-a

    <Directory "/var/www/site-a">
        AllowOverride None
        Require all granted
    </Directory>

    ErrorLog logs/site-a_error.log
    CustomLog logs/site-a_access.log combined
</VirtualHost>
```

### 1.3 サービス再起動とポートバインド検証

設定反映のため `httpd` サービスを再起動し、ポート8080でリッスンしていることを確認します。

```bash
sudo systemctl restart httpd
sudo ss -tulpn | grep httpd
```

出力例:

```text
tcp   LISTEN 0      511          127.0.0.1:8080            *:*    users:(("httpd",pid=1234,fd=4))
```

---

## 2. Nginxのインストールとリバースプロキシ設定

### 2.1 パッケージ導入と自動起動設定
Rocky Linux 9の公式リポジトリよりNginxをインストールします。

```bash
sudo dnf install -y nginx
sudo systemctl start nginx
sudo systemctl enable nginx
```

### 2.2 リバースプロキシブロックの構築

Nginx設定ディレクトリ配下にプロキシ設定ファイル `/etc/nginx/conf.d/proxy.conf` を作成します。

```nginx
# /etc/nginx/conf.d/proxy.conf
server {
    listen 80;
    server_name site-a.example.com www.site-a.example.com;

    location / {
        proxy_pass http://127.0.0.1:8080;

        # クライアント情報の伝搬
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

各ディレクティブの役割:
* `proxy_pass http://127.0.0.1:8080;`: 受信したリクエストをローカルのApache（ポート8080）へ中継します。
* `proxy_set_header Host $host;`: クライアントが要求したオリジナルのHostヘッダーを維持し、Apache側のVirtualHost判定を正しく機能させます。
* `proxy_set_header X-Real-IP $remote_addr;`: クライアントの送信元IPアドレスをバックエンドへ明示的に伝達します。
* `proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;`: プロキシ経由のクライアントIPアドレスリストを追記します。
* `proxy_set_header X-Forwarded-Proto $scheme;`: 元のリクエストプロトコル（httpまたはhttps）を伝搬します。

---

## 3. SELinuxポリシー調整と設定適用

Rocky Linux 9ではSELinuxがデフォルトで有効化（Enforcing）されており、Webサーバープロセスから外部・内部ネットワークソケットへのアウトバウンド通信が制限されています。この制限を解除しない場合、NginxからApacheへの通信が遮断され `502 Bad Gateway` が発生します。

### 3.1 ネットワークリレーの永続的許可

`setsebool` コマンドで `httpd_can_network_connect` を有効化します。

```bash
sudo setsebool -P httpd_can_network_connect 1
```

### 3.2 構文チェックとサービスリロード

設定ファイルの文法を確認後、サービスをリロードします。

```bash
sudo nginx -t
sudo systemctl reload nginx
```

---

## 4. 動作検証プロトコル

正常にプロキシが機能しているか、ポートバインドおよびHTTPヘッダーレスポンスを確認します。

### 4.1 ポートバインド状態の確認

```bash
sudo ss -tulpn | grep -E '80|8080'
```

出力例:

```text
tcp   LISTEN 0      511    0.0.0.0:80        0.0.0.0:*    users:(("nginx",pid=5678,fd=6))
tcp   LISTEN 0      511          127.0.0.1:8080            *:*    users:(("httpd",pid=1234,fd=4))
```

### 4.2 HTTPレスポンスの疎通確認

```bash
curl -I -H "Host: site-a.example.com" http://127.0.0.1
```

出力例:

```text
HTTP/1.1 200 OK
Server: nginx/1.20.1
Date: Mon, 07 Sep 2026 09:00:00 GMT
Content-Type: text/html; charset=UTF-8
Connection: keep-alive
```

---

## 5. 問題の切り分け

### 5.1 Nginx起動失敗 (`Job for nginx.service failed`)
* <b>原因</b>: Apacheがポート80を占有したままNginxを起動した場合に発生。
* <b>確認・復旧手順</b>:

  ```bash
  # 80番ポートを占有しているプロセスの特定
  sudo ss -tulpn | grep :80

  # httpdの設定を確認後、再起動して80番を解放
  sudo systemctl restart httpd
  sudo systemctl start nginx
  ```

### 5.2 502 Bad Gateway エラー

* <b>原因1</b>: バックエンドのApacheが停止している、または指定ポート（8080）で応答していない。
* <b>原因2</b>: SELinuxによってNginxから内部ポートへの接続が拒否されている。
* <b>確認・復旧手順</b>:

  ```bash
  # Apacheの稼働確認
  sudo systemctl status httpd

  # SELinux Boolean状態の確認
  sudo getsebool httpd_can_network_connect
  # off の場合は以下を実行
  sudo setsebool -P httpd_can_network_connect 1

  # Nginxエラーログの詳細確認
  sudo tail -n 20 /var/log/nginx/error.log
  ```

---

## 6. 運用時の注意点

* <b>ヘッダー透過性の維持</b>: プロキシを挟む構成では、Apache側のアクセスログに記録されるIPが `127.0.0.1` に置き換わらないよう、Apache側で `remoteip_module`（`RemoteIPHeader X-Forwarded-For`）の導入を検討してください。
* <b>構成の拡張性</b>: Nginxをフロントエンドに集約することで、将来的なTLS終端（Let's Encrypt / Certbot連携）や静的コンテンツの直接配信、Rate Limiting設定を容易に拡張できます。

## 関連資料

- [httpd.apache.org · bind](https://httpd.apache.org/docs/2.4/bind.html)
- [Apache 経由で Tomcat のログイン後だけ 404 になる場合](/p/apache-tomcat-mod-proxy-integration/)
