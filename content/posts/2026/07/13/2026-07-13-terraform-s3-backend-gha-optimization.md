---
slug: "terraform-s3-backend-gha-optimization"
date: 2026-07-13T10:13:55+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Terraform init で S3 バックエンドに変数を使えないとき"
description: "初期化が止まったら、変数の値を変える前に backend ブロックを見ます。環境ごとにバケットと状態ファイルのキーを記録し、別環境の状態を参照しないようにします。"
tags: ["GitHub-Actions", "AWS", "CI", "Configuration"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/terraform/", "/tags/terraform/page/1/", "/tags/s3-backend/", "/tags/s3-backend/page/1/"]
---

`terraform init` が `Variables not allowed` で止まり、エラーが `backend "s3"` 内の `var.bucket` を指していれば、先にバックエンドの入力方法を確認します。`-var-file` は通常の入力変数用で、バックエンドの設定を渡す場所ではありません。

## どのファイルに何を書くか

新規の検証専用ディレクトリを使います。最初のファイルにバックエンドの種類だけを書き、次のファイルには属性を直接書きます。既存の本番環境では試しません。

```hcl
# backend.tf
terraform {
  backend "s3" {}
}
```

```hcl
# lab.s3.tfbackend
bucket = "replace-with-your-lab-bucket"
key    = "sandbox/service-a/terraform.tfstate"
region = "ap-northeast-2"
```

検証用に所有しているバケットの名前、未使用のキー、実際のリージョンに置き換えます。認証は許可された環境の仕組みから与え、鍵をファイルにもコマンド引数にも入れません。

`terraform init -backend-config=lab.s3.tfbackend` を実行すると、初期化時に2つを組み合わせます。バックエンド用のファイルにもう一度 `terraform { ... }` を書く必要はありません。

## 次に出たメッセージを区別する

| 表示 | 確認先 |
| --- | --- |
| `Variables not allowed` | 他の `.tf` に残る参照式、実行ディレクトリ |
| `AccessDenied` | 実行主体とバケット、キーへの権限 |
| バックエンドの変更や移行の確認 | 以前の作業ディレクトリや既存 state を使っていないか |

最後のケースではその場で移行を選択せず、元の保存先と意図した保存先を所有者と確認します。初期化に成功しても state の内容が意図どおりとは限りません。`.terraform` と保存した plan はバックエンド情報を含み得るので、共有ログに添付しません。

## 参考資料と次の手順

- [Terraform · Partial configuration](https://developer.hashicorp.com/terraform/language/backend#partial-configuration)
- [Terraform · S3](https://developer.hashicorp.com/terraform/language/backend/s3)
- [マージ後に GitHub Actions のテストが消えたら](/p/github-actions-ci-pipeline-diagnostics-merge-resolution/)
