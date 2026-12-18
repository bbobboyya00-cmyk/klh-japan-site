---
title: "API Gateway HTTP APIとCognito JWTオーソライザーによる境界認証アーキテクチャの検証"
slug: "api-gateway-cognito-jwt-authorizer"
date: 2026-12-13T10:10:05+09:00
draft: false
lastmod: 2026-12-19T07:35:00+09:00
image: ""
description: "API Gateway HTTP APIとAmazon CognitoによるJWTオーソライザー構築における401/403エラーの切り分けとルートスコープ検証手順を解説します。"
categories: ["Backend Architecture"]
tags: ["api-gateway", "cognito", "jwt", "oauth2", "aws-lambda"]
author: "K-Life Hack"
---

マイクロサービスアーキテクチャの拡大に伴い、バックエンドコンピュート層（AWS Lambdaなど）で個別にトークン検証や権限確認を実行する設計は、実行コストの増大と実装の重複を招きます。未検証のリクエストが内部ネットワークやコンピュートリソースへ到達すると、関数呼び出し回数の急増によるコールドスタート遅延やスロットリング、データストアのスループット枯渇といった運用リスクが顕在化します。こうした課題を防ぐため、API境界であるAPI Gateway HTTP API層でAmazon Cognitoが発行するJWT（JSON Web Token）を暗号学的に検証し、認可スコープに合致しないトラフィックをエッジで遮断するアーキテクチャ設計が必要です。

本稿では、CognitoをIdP（Identity Provider）とするネイティブJWTオーソライザーの実装仕様、OAuth 2.0スコープによるルート単位の制御、HTTP 401および403ステータスコードの障害切り分け手順を実務視点で整理します。

## 1. JWTオーソライザーのアーキテクチャと検証境界

API Gateway HTTP APIのネイティブJWTオーソライザーは、Cognitoから発行されたベアラートークンをエッジレイヤーで自動検証します。ダウンストリームのLambdaやDynamoDBに到達する前に、未認証・未認可のリクエストを遮断する多層防御を構成します。

```text
[ Client Application ]
          │
          │ (1) Client Credentials Flow
          ▼
   [ Amazon Cognito ]
          │
          │ (2) Returns Signed Access Token (JWT)
          ▼
[ API Gateway HTTP API (Edge Layer) ]
          │
    [ JWT Authorizer ]
     ├── 署名検証 (JWKS取得と検証)
     ├── 有効期間検証 (nbf < Current Time < exp)
     ├── 発行者検証 (iss claim == Issuer URL)
     ├── 対象者検証 (aud / client_id claim == Audience)
     └── OAuth 2.0 Scope解決 (ルート定義との照合)
          │
          │ (3) 認証・認可成功時のみコンテキストを伝播
          ▼
     [ AWS Lambda ]
          │
          │ (4) PutItem / UpdateItem / GetItem
          ▼
   [ Amazon DynamoDB ]
```

### オーソライザー内部の評価プロセス

1. <b>暗号署名の検証</b>: IdPのJWKSエンドポイント（<code>https://cognito-idp.&lt;REGION&gt;.amazonaws.com/&lt;USER_POOL_ID&gt;/.well-known/jwks.json</code>）から公開鍵を取得し、署名の正当性を確認します。

2. <b>トークンクレームの検証</b>: <code>exp</code>（有効期限）、<code>nbf</code>（利用可能時刻）、<code>iss</code>（Issuer URL）を評価します。

3. <b>Audience評価ロジック</b>: 設定された<code>Audience</code>値は、トークン内の<code>aud</code>クレームと照合されます。ただし、CognitoのClient Credentialsフローで発行されるAccess Tokenのように<code>aud</code>が存在しない場合、フォールバックとして<code>client_id</code>クレームが評価対象となります。

4. <b>スコープ検証</b>: ルートに定義された認可スコープ（Authorization Scopes）がトークン内の<code>scope</code>クレームに含まれているかを評価します。

## 2. API Gateway設定パラメータ

コンソールまたはIaC（Terraform/CloudFormation）で指定する必須パラメータは以下の通りです。

### オーソライザー設定値

* <b>Authorizer Type</b>: `JWT`
* <b>Identity Source</b>: `$request.header.Authorization`
* <b>Issuer URL</b>: `https://cognito-idp.ap-northeast-2.amazonaws.com/<user_pool_id>`
* <b>Audience</b>: `<cognito_app_client_id>`

### ルートおよびスコープ設計

短縮URLサービス（Short URL Engine）を想定した場合のルート認可マッピングです。

| HTTP Method | Route Path | Authorizer | Authorization Scopes | 想定される用途 |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/shorturl-sec/createUrl` | Cognito-JWT-Authorizer | `surl/create` | 短縮URLの新規生成 |
| `PUT` | `/shorturl-sec/updateUrl/{token}` | Cognito-JWT-Authorizer | `surl/update` | 既存短縮URLの宛先更新 |
| `GET` | `/shorturl-sec/redirect/{token}` | `NONE` (認証なし) | なし | エンドユーザー向け公開リダイレクト |

⚠️ <b>注意（論理和評価仕様）</b>: 単一のルートに複数のスコープを指定した場合、API Gatewayは<b>OR（論理和）</b>として評価します。指定スコープのいずれか1つを満たすトークンであれば通過するため、権限昇格を防ぐにはメソッドごとに必要最小限の単一スコープをバインドする運用が必要です。

## 3. HTTP 401 Unauthorized と HTTP 403 Forbidden の切り分け論理

障害発生時、返却されたHTTPステータスコードを基に問題の所在を迅速に切り分ける必要があります。

```text
                       [ クライアントリクエスト受信 ]
                                     │
                                     ▼
                    [ トークン署名・有効期間・クレーム合致? ]
                               │            │
                              No           Yes
                               │            │
                               ▼            ▼
                        [ HTTP 401 ]   [ 要求スコープがトークンに存在? ]
                        Unauthorized            │            │
                                               No           Yes
                                                │            │
                                                ▼            ▼
                                         [ HTTP 403 ]   [ Lambda実行へ移行 ]
                                          Forbidden
```

### HTTP 401 Unauthorized（認証レイヤーの失敗）

* `Authorization`ヘッダーに`Bearer `プレフィックスが抜けている、またはヘッダー自体が送信されていない。
* トークンの有効期限（`exp`）が経過している。
* オーソライザーに設定された`Issuer`とトークンの`iss`が不一致。
* トークン内の`client_id`（または`aud`）がオーソライザーの`Audience`と不一致。

### HTTP 403 Forbidden（認可レイヤーの失敗）

* トークン自体は正常に署名・検証されているが、ルートで指定されたスコープ（例: `surl/update`）がトークンの`scope`クレームに含まれていない（例: `surl/create`しか保持していないクライアントがPUTを実行した場合）。
* ※Lambda内部のビジネスロジックやAWS WAFによる拒否でも403が返る場合があるため、CloudWatch Access Logsの`$context.authorizer.error`を追跡してエッジ拒否かアプリケーション層拒否かを特定します。

## 4. Troubleshooting

実環境における典型的なエラーケースと、その検証ログおよび復旧ワークフローです。

### ケース1: トークン取得後に発生する401 Unauthorized

Cognitoのトークンエンドポイントから取得したトークンでリクエストを送信した際、即座に401が返却される場合があります。代表的な原因はClient Credentialsで取得したトークンにおける<code>aud</code>クレーム欠落と<code>Audience</code>設定の不整合です。

```bash
# トークンクレームのデコード確認
echo "<jwt_access_token>" | cut -d. -f2 | base64 -d 2>/dev/null | jq .
```

デコード結果に<code>aud</code>キーが存在せず、<code>client_id</code>キーのみが存在する場合、API Gatewayの<code>Audience</code>フィールドに登録した値がCognitoのApp Client IDと完全に一致しているか再確認します。

### ケース2: 403 Forbidden発生時のスコープ検証と端末ログ

正しいトークンを送信しているにもかかわらず、更新エンドポイント（PUT）で403が返る場合の検証手順です。

```text
$ curl -i -X PUT "https://abc12345.execute-api.ap-northeast-2.amazonaws.com/test/shorturl-sec/updateUrl/xyz890" \
    -H "Authorization: Bearer eyJraWQiOiJ4eXoiLCJhbGciOiJSUzI1NiJ9..." \
    -H "Content-Type: application/json" \
    -d '{"origin_url":"https://example.com/updated"}'

HTTP/1.1 403 Forbidden
Date: Sun, 13 Dec 2026 06:12:00 GMT
Content-Type: application/json
Content-Length: 23

{"message":"Forbidden"}
```

API Gatewayのアクセスログにて認可拒否を確認します。

```text
$ aws logs tail /aws/vendedlogs/http-api --since 5m --format short

2026-12-13T06:12:00.104Z [AUTHORIZER] Request denied: Token scopes [surl/create] do not match required route scopes [surl/update]
```

トークン再発行時にCognito側のOAuth Scope設定（カスタムスコープ）へ<code>surl/update</code>を追加し、トークン要求ペイロードを修正することで正常に認可を通過させます。

### ケース3: 正常疎通時のステータス遷移ログ

設定修正後の端末実行ログです。POSTによる作成（201）、PUTによる更新（200）、公開エンドポイントでのリダイレクト（302）が整合していることを確認します。

```text
# 1. 新規作成リクエスト (POST)
$ curl -i -X POST "https://abc12345.execute-api.ap-northeast-2.amazonaws.com/test/shorturl-sec/createUrl" \
    -H "Authorization: Bearer $ACCESS_TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"origin_url":"https://example.com/target"}'

HTTP/1.1 201 Created
Content-Type: application/json
Date: Sun, 13 Dec 2026 06:15:01 GMT
Content-Length: 64

{"short_token":"xyz890","origin_url":"https://example.com/target"}

# 2. 宛先更新リクエスト (PUT)
$ curl -i -X PUT "https://abc12345.execute-api.ap-northeast-2.amazonaws.com/test/shorturl-sec/updateUrl/xyz890" \
    -H "Authorization: Bearer $ACCESS_TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"origin_url":"https://example.com/updated"}'

HTTP/1.1 200 OK
Content-Type: application/json
Date: Sun, 13 Dec 2026 06:15:02 GMT
Content-Length: 57

{"status":"success","message":"URL updated successfully"}

# 3. 認証なしリダイレクト (GET)
$ curl -i "https://abc12345.execute-api.ap-northeast-2.amazonaws.com/test/shorturl-sec/redirect/xyz890"

HTTP/1.1 302 Found
Location: https://example.com/updated
Date: Sun, 13 Dec 2026 06:15:03 GMT
Content-Length: 0
```

## 5. バックエンドデータストア整合性とLambdaコンソールテストの注意点

AWS Lambdaコンソールの「Test」機能を用いてテストイベントを流し、モッククレーム（<code>requestContext.authorizer.jwt.claims</code>）を注入した場合、関数ロジックとDynamoDB間の書き込み検証は可能です。しかし、この手法は以下の実レイヤーを一切通過しません。

* TLSハンドシェイクおよびネットワークトランスポート
* API Gatewayによるヘッダー解析と署名検証
* Cognito JWKSエンドポイントとの鍵照合
* ルートレベルのスコープ適合性評価

したがって、コンソールテストでHTTP 200/201が返却されても、JWT認証基盤が正しく稼働している証明にはなりません。検証作業は必ず実際のAPI Gateway公開URLに対してHTTPクライアント経由でリクエストを実行し、DynamoDBテーブルの状態遷移（<code>PutItem</code>、<code>UpdateItem</code>）を合わせて追跡する必要があります。

## Operational Notes

💡 <b>変更反映の確実化</b>: API Gateway HTTP APIでオーソライザー定義やルートスコープを修正した後、ステージの「自動デプロイ（Auto-deploy）」が有効化されていない場合は、明示的にデプロイを実行しなければ反映されません。

⚠️ <b>フェイルオープン回避</b>: 認可エラー調査時にトラブルシューティング目的でオーソライザーを<code>NONE</code>へ変更する行為は厳禁です。変更がステージにデプロイされた瞬間に内部エンドポイントが無認証でインターネットへ公開されるため、必ずステージを分離するかログベースの解析で対応してください。

🛠️ <b>公開リダイレクト保護</b>: 認可を外した<code>GET /redirect/{token}</code>ルートに対しては、不正な宛先への転送を防ぐOpen Redirect検証ロジックをLambda内部に実装し、レートリミットまたはAWS WAFによるリクエスト頻度制御を併用してください。</jwt_access_token></cognito_app_client_id></user_pool_id>