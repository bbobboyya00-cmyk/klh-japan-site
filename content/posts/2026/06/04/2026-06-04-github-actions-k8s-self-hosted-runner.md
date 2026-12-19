---
slug: "github-actions-k8s-self-hosted-runner"
date: 2026-06-04T18:02:34+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "GitHub Actions だけが Kubernetes に接続できないとき"
description: "手元の端末とランナーで同じ操作をしても、参照する設定と経路は別です。ジョブが始まらない場合と、開始後に kubectl が失敗する場合を切り分けます。"
tags: ["GitHub-Actions", "Kubernetes"]
aliases: ["/p/github-actions-self-hosted-k8s-cicd/", "/p/github-actions-windows-runner-kubernetes/", "/p/github-actions-windows-runner-kubernetes/", "/p/github-actions-windows-runner-kubernetes/", "/p/github-actions-windows-runner-kubernetes/", "/p/github-actions-windows-runner-kubernetes/"]
lastmod: 2026-12-19T18:15:00+09:00
---

手元の端末とランナーで同じ操作をしても、参照する設定と経路は別です。ジョブが始まらない場合と、開始後に kubectl が失敗する場合を切り分けます。

## 実行された環境を特定する

待機中なら runs-on のラベル、ランナーグループの利用範囲、オンライン状態を確認します。実行中なら信頼できるジョブ内で次を確認します。staging は対象の名前空間に置き換えます。

```bash
kubectl config current-context
kubectl auth can-i get deployments -n staging
kubectl -n staging get deployments
```

## 最後に成功した段階から考える

current-context の成功は設定を読めたことを示すだけです。名前解決や接続待ちで止まれば、ランナー側の DNS と API エンドポイントへの経路を確認します。

can-i が no なら主体、名前空間、操作を照合します。一覧取得は list 権限が必要です。get が yes でも一覧が拒否されたら can-i list deployments で比較します。

証明書の解析に失敗したら、改行の欠落や二重エンコードを配布元で点検します。Base64 は元に戻せる表現です。設定全文や復号した認証情報をログへ出力せず、証明書の検証も維持します。

参考資料 · [docs.github.com](https://docs.github.com/en/actions/concepts/runners/self-hosted-runners)

関連記事 · [Keycloak でログインできても Pod のログだけ読めないとき](/p/k8s-oidc-keycloak-rbac-integration/)
