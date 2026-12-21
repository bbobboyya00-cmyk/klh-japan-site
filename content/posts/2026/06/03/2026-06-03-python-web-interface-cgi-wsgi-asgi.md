---
slug: "python-web-interface-cgi-wsgi-asgi"
date: 2026-06-03T09:08:46+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "Python の WSGI と ASGI を接続の寿命から比べる"
description: "短い HTTP 応答と長時間続く双方向の接続を一つずつ想定します。必要なプロトコルと、処理が待ち時間に何を占有するかで実行方式を比較します。"
tags: ["Python", "HTTP", "Streaming"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/wsgi/", "/tags/wsgi/page/1/", "/tags/asgi/", "/tags/asgi/page/1/"]
---

短い HTTP 応答と長時間続く双方向の接続を一つずつ想定します。必要なプロトコルと、処理が待ち時間に何を占有するかで実行方式を比較します。

## 1. CGI (Common Gateway Interface) の構造と限界

CGIは、ウェブサーバーが外部プログラムと対話するための最も初期の標準プロトコルです。その核心は「リクエストごとのプロセス生成」モデルにあります。

### 動作ロジック

1. ウェブサーバーがHTTPリクエストを受信します。

2. サーバーはリクエストごとに新しいOSプロセスをフォークし、Pythonインタプリタとスクリプトを実行します。

3. スクリプトは標準出力（stdout）に結果を書き込み、プロセスは終了します。

4. サーバーがその出力をHTTPレスポンスとしてクライアントに返却します。

### 技術的課題

このモデルは、リクエストごとにインタプリタのロードと環境の初期化が発生するため、オーバーヘッドが極めて大きく、高トラフィック環境での運用には適しません。プロセス分離による安全性は確保されますが、リソース効率の観点から現代のシステムでは殆ど採用されません。

## 2. WSGI (Web Server Gateway Interface) による最適化

CGIのオーバーヘッドを解消するために策定されたのがWSGIです。WSGIは、Pythonアプリケーションを永続的なプロセスとしてメモリ上に保持し、リクエストを処理する標準的なインターフェースを提供します。

### 実装の要諦

WSGIでは、アプリケーションは「呼び出し可能オブジェクト（Callable）」として定義されます。サーバーはこのオブジェクトを一度ロードすれば、プロセスを再起動することなく繰り返し呼び出すことが可能です。

```python
def application(environ, start_response):
    status = '200 OK'
    headers = [('Content-Type', 'text/plain; charset=utf-8')]
    start_response(status, headers)
    return [b"Hello, WSGI World"]
```

現在のプロダクション環境では、Nginxをリバースプロキシとし、GunicornをWSGIサーバー（WAS）として配置する構成が一般的です。

## 3. ASGI (Asynchronous Server Gateway Interface) への移行

WSGIは同期的なリクエスト・レスポンスサイクルを前提として設計されているため、WebSocketsやLong Polling、HTTP2といったモダンな非同期通信の処理に制約があります。これを解決するために登場したのがASGIです。

### ASGIの特性

ASGIはWSGIの精神を継承しつつ、Pythonの`async/await`構文をネイティブにサポートします。これにより、単一のプロセスで数千の同時接続を非同期I/Oによって効率的に管理することが可能となりました。

```python
async def application(scope, receive, send):
    if scope['type'] == 'http':
        await send({
            'type': 'http.response.start',
            'status': 200,
            'headers': [
                (b'content-type', b'text/plain'),
            ],
        })
        await send({
            'type': 'http.response.body',
            'body': b'Hello, ASGI World',
        })
```

## 4. WAS (Web Application Server) レイヤーの定義

システムアーキテクチャにおいて、Webサーバー（Nginx, Apache）とWAS（Gunicorn, Uvicorn）の役割分担を明確に定義することが重要です。

- <b>Web Server</b>: 静的ファイルの配信、SSL/TLS終端、リバースプロキシ、負荷分散を担当します。

- <b>WAS</b>: ビジネスロジックの実行、データベース操作、動的コンテンツの生成を担当します。Pythonエコシステムでは、WSGI/ASGIサーバーがこのWAS層に該当します。

## 5. フレームワークのアーキテクチャ比較

### Django

WSGI時代に設計されたフルスタックフレームワークであり、ORMや管理画面などの機能を包括しています。Django 3.0以降、ASGIのネイティブサポートが追加され、同期・非同期の両方のビューを共存させることが可能になりました。

### FastAPI

最初からASGIを前提に構築されたモダンなフレームワークです。非同期I/Oを最大限に活用し、特にAI/機械学習モデルの推論エンドポイントなど、I/Oバウンドなタスクにおいて高いスループットを発揮します。型ヒントを活用した自動ドキュメント生成など、開発効率の面でも最適化されています。

## 関連資料

- [asgi.readthedocs.io · introduction](https://asgi.readthedocs.io/en/latest/introduction.html)
- [React の画面を開き直すと SSE の受信が重なる場合](/p/react18-sse-streaming-implementation/)
