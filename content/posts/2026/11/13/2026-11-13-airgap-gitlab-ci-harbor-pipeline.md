---
slug: "airgap-gitlab-ci-harbor-pipeline"
date: 2026-11-13T11:32:57+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "閉域 GitLab CI で Harbor のイメージ取得が止まる場所"
description: "ジョブ開始前に失敗するなら実行用イメージ、Dockerfile の処理中ならベースイメージを調べます。認証と CA の設定が必要な場所が異なるためです。"
tags: ["GitLab-CI", "CI"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/kubespray/", "/tags/kubespray/page/1/", "/tags/harbor/", "/tags/harbor/page/1/"]
---

Harbor からイメージが取れないとき、最初に探すのは `docker login` の出力よりも、ジョブの最初の行まで到達した証拠です。GitLab の Docker executor はジョブ用コンテナを作るため、スクリプトの開始前にイメージを用意します。

## 取得先を一つに絞る

信頼できる検証用 Runner での例です。レジストリ名とタグ、Runner のラベルは自分の環境に置き換えます。シェルが起動できる既知の小さなイメージを指定し、Runner が `always` を許可していることを確認します。既存ジョブの共通設定やサービスを継承しない、独立した検証プロジェクトを使います。

```yaml
pull_probe:
  image:
    name: harbor.example.org/ci/shell:probe
    pull_policy: always
  tags: [harbor-test]
  variables:
    GIT_STRATEGY: none
  script:
    - echo "job shell reached"
```

## 最初に失敗した行を読む

| ログの位置 | 先に確認すること |
| --- | --- |
| Pending のまま | 対象 Runner の状態とタグ。取得は始まっていない |
| `Pulling docker image` の直後 | 表示されたイメージ名。ジョブ用か、Runner の helper 用かを区別 |
| `x509` で失敗 | 取得するデーモンが信頼する CA とレジストリのホスト名 |
| `unauthorized` で失敗 | 取得時に使える認証設定と対象プロジェクトの読み取り権限 |
| `job shell reached` の後で別のビルドが失敗 | そのビルドの `FROM`、ビルダーの DNS、証明書と認証 |

前半で失敗している場合、同じジョブの `before_script` にログイン処理を足しても間に合いません。閉域環境では helper イメージの取得先にも注意します。証明書の検証は無効にせず、認証情報をジョブログに出力しません。

## 成功したのに本番だけ失敗する場合

この試験ではソースの取得もビルドも行いません。元のジョブと Runner、イメージのダイジェスト、取得ポリシーをそろえ、サービス、チェックアウト、ビルドを一つずつ戻すと失敗箇所を特定できます。

## 参考資料と次の手順

- [GitLab · Docker images in jobs](https://docs.gitlab.com/ci/docker/using_docker_images/)
- [GitLab Runner · Docker executor](https://docs.gitlab.com/runner/executors/docker/)
- [GitLab Runner で Docker の接続先が競合するとき](/p/gitlab-ci-dind-dood-architecture-conflict/)
