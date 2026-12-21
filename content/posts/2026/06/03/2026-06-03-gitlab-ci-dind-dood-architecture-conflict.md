---
slug: "gitlab-ci-dind-dood-architecture-conflict"
date: 2026-06-03T23:55:46+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "GitLab Runner で Docker の接続先が競合するとき"
description: "CI ジョブが使うデーモンを一つに決めます。ホストのソケットを渡すと強い権限が及ぶため、信頼できないジョブとは共有せず、分離した検証環境で比較します。"
tags: ["Docker", "GitLab-CI", "CI"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/docker-in-docker/", "/tags/docker-in-docker/page/1/", "/tags/dood/", "/tags/dood/page/1/"]
---

GitLab の Docker executor でジョブが始まっても、ジョブ内の Docker CLI が使うデーモンまで同じとは限りません。Runner がコンテナを作る接続先と、コンテナ内で `docker build` を受け付ける接続先を分けて記録します。

## 設定と観測を照合する

検証用の隔離された Runner で、既存の接続先が信頼できることを先に確認します。以下はジョブ内で実行する読み取り用の例です。環境変数の値や証明書をまとめてログに出しません。コンテキスト名も公開前に伏せます。

```bash
for key in DOCKER_HOST DOCKER_CONTEXT DOCKER_TLS_VERIFY DOCKER_CERT_PATH; do
  if printenv "$key" >/dev/null; then echo "$key is set"; fi
done
if test -S /var/run/docker.sock; then echo "local socket exists"; fi
docker context show
docker version --format '{{.Client.Version}} -> {{.Server.Version}}'
```

| 観測 | 次に調べる箇所 |
| --- | --- |
| CLI が見つからない | ジョブ用イメージにクライアントがあるか |
| ソケットがあるが別のホストで失敗 | コマンドの明示指定、`DOCKER_CONTEXT`、`DOCKER_HOST` |
| サービス名が解決しない | DinD サービスの有無とネットワークの別名 |
| 証明書のエラー | サービスとクライアントで TLS 設定と証明書の受け渡しが一致するか |

## 成功しても接続先が正しいとは限らない

ホストのソケット共有では同じデーモン上の他のジョブにも影響し得ます。読み取り専用マウントだけでは API の操作権限を制限できません。DinD はサービス側の別デーモンを使い、その起動条件や証明書が必要です。

接続できないからといってソケット共有と DinD を同時に追加したり、権限を広げたりしません。選んだ構成に不要な設定を検証用コピーから一つずつ外し、管理者が意図した接続先と照合してからビルドを再開します。

## 参考資料と次の手順

- [GitLab · Docker builds](https://docs.gitlab.com/ci/docker/using_docker_build/)
- [Docker · CLI environment](https://docs.docker.com/reference/cli/docker/)
- [閉域 GitLab CI で Harbor のイメージ取得が止まる場所](/p/airgap-gitlab-ci-harbor-pipeline/)
- [BuildKit の secret がどの RUN まで見えるか、ダミー値で確かめる](/p/docker-buildx-bake-secrets-management/)
