---
slug: "terraform-s3-backend-gha-optimization"
date: 2026-07-13T10:13:55+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Terraform init で S3 バックエンドに変数を使えないとき"
description: "初期化が止まったら、変数の値を変える前に backend ブロックを見ます。環境ごとにバケットと状態ファイルのキーを記録し、別環境の状態を参照しないようにします。"
tags: ["terraform", "s3-backend", "github-actions"]
lastmod: 2026-12-19T18:15:00+09:00
---

初期化が止まったら、変数の値を変える前に backend ブロックを見ます。環境ごとにバケットと状態ファイルのキーを記録し、別環境の状態を参照しないようにします。

> 以下のログと数値は読み方を示す例です。環境ごとに出力は異なります。

## Terraform Backendにおける変数の制約と解決

環境（dev/prod）ごとにバックエンド構成を柔軟に変更するため、variables.tf で定義した変数を使用して backend "s3" ブロックを記述する構成を試行しました。当初、S3バケット名やリージョンを変数化して定義しました。

```hcl
# variables.tf
variable "s3_backend" {
  type        = string
  description = "The ARN of the S3 Backend for storing Terraform State"
}

variable "region" {
  type        = string
  description = "AWS Region Code"
}

# backend.tf (エラーが発生する構成)
terraform {
  backend "s3" {
    bucket = var.s3_backend
    key    = "dev/"
    region = var.region
  }
}
```

この状態で terraform init を実行すると、以下のエラーが送出されます。これはTerraformの初期化プロセスにおける仕様に起因するものです。

```text
Initializing the backend...

╷
│ Error: Variables not allowed
│
│   on backend.tf line 3, in terraform:
│    3:     bucket = var.s3_backend
│
│ Variables may not be used here.
╵
```

Terraformのアーキテクチャ上、バックエンドの初期化は変数（Variables）、関数（Functions）、ローカル変数（Locals）が評価される前に行われます。そのため、backend ブロック内で var. 参照を使用することは言語仕様として許可されていません。この制約を回避するため、バックエンド構成にはハードコードされた文字列を使用するか、実行時に -backend-config オプションを利用して外部から値を注入する必要があります。今回は静的な構成ファイルとして再定義を行いました。

## S3オブジェクトキーの命名規則に関する制約

バックエンド構成を修正する際、S3内のパスを指定する key パラメータの記述においてもエラーが発生しました。以下は無効なキー指定の例です。

```hcl
terraform {
  backend "s3" {
    bucket = "example-static-web-sre-state-storage"
    key    = "dev/" # エラーの原因
    region = "ap-northeast-2"
  }
}
```

実行時に送出されたエラーログは、パスの指定形式に問題があることを示しています。

```text
╷
│ Error: Invalid Value
│
│   on backend.tf line 4, in terraform:
│    4:     key    = "dev/"
│
│ The value must not start or end with "/"
```

S3バックエンドの key はディレクトリではなく、特定のステートファイルを指すオブジェクトキーである必要があります。末尾の / を削除し、明示的なファイル名を指定することで解決しました。

```hcl
terraform {
  backend "s3" {
    bucket = "example-static-web-sre-state-storage"
    key    = "dev/state.tfstate"
    region = "ap-northeast-2"
  }
}
```

## GitHub Actionsによるパスフィルタリングの最適化

モノレポ構成や複数の環境ディレクトリを持つプロジェクトでは、特定のディレクトリに変更があった場合のみワークフローをトリガーさせることが、計算リソースの節約とデプロイの安全性確保に繋がります。当初、特定のディレクトリを指定する際に末尾を / で終了させていましたが、これではサブディレクトリ内のファイル変更を検知できない場合があります。

```yaml
on:
  push:
    paths:
      - 'aws/2026/05/static-web-sre/src/environments/dev/' # 不十分な検知
```

GitHub Actionsの仕様では、ディレクトリ配下のすべての変更を再帰的に監視するために ** ワイルドカードを使用することが推奨されます。以下は、IAMロールの確認を目的とした、パスフィルタリング適用後のワークフロー構成です。

```yaml
name: Show Current IAM Role

on:
  push:
    branches:
      - dev
    paths:
      - 'aws/2026/05/static-web-sre/src/environments/dev/**'
  workflow_dispatch:

env:
  AWS_REGION: ap-northeast-2
  DEV_ROLE: arn:aws:iam::123456789012:role/github_action-dev_branch

permissions:
  id-token: write
  contents: read

jobs:
  show-iam-role:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v5

      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v6.2.1
        with:
          role-to-assume: ${{ env.DEV_ROLE }}
          aws-region: ${{ env.AWS_REGION }}

      - name: Show IAM Role
        run: |
          aws sts get-caller-identity
```

## 動作確認の例

初期化と接続先を確認するための出力例です。アカウントの識別だけでは、状態ファイルの読み書きが許可されていることまでは確認できません。

```text
$ terraform init

Initializing the backend...
Successfully configured the backend "s3"!

$ aws s3api list-objects --bucket example-static-web-sre-state-storage --query 'Contents[].Key'
[
    "dev/state.tfstate",
    "prod/"
]

$ aws sts get-caller-identity
{
    "UserId": "AROAXXXXXXXXXXXXXXXXX:github-actions-session",
    "Account": "123456789012",
    "Arn": "arn:aws:sts::123456789012:assumed-role/github_action-dev_branch/github-actions-session"
}
```

## 関連資料

- [developer.hashicorp.com · backend](https://developer.hashicorp.com/terraform/language/backend)
- [マージ後に GitHub Actions のテストが消えたら](/p/github-actions-ci-pipeline-diagnostics-merge-resolution/)
