---
slug: "k8s-oidc-keycloak-rbac-integration"
date: 2026-11-15T11:52:03+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "Keycloak でログインできても Pod のログだけ読めないとき"
description: "Pod 一覧を見られる人がログを読めない場合、認証のやり直しより先に、要求しているリソースと操作を比較します。"
tags: ["Kubernetes", "Access-Control", "Authentication"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/oidc/", "/tags/oidc/page/1/", "/tags/rbac/", "/tags/rbac/page/1/"]
---

Pod 一覧を見られる人がログを読めない場合、認証のやり直しより先に、要求しているリソースと操作を比較します。

## 同じ利用者、同じ名前空間で比較する

対象の利用者として、サブリソース指定に対応した kubectl で実行します。管理者の設定に切り替えると再現条件が変わります。

```bash
kubectl config current-context
kubectl auth can-i get pods -n demo
kubectl auth can-i list pods -n demo
kubectl auth can-i get pods --subresource=log -n demo
```

## yes、yes、no の読み方

最後だけ no なら、pods と pods/log の違いが手掛かりです。ログに機密情報が含まれることもあるため、意図的な制限かを担当者に確認します。

全項目が no の場合は、名前空間と RoleBinding の対象、認証側が渡すグループ名と接頭辞を照合します。トークン全文を共有する必要はありません。

認証エラーで判定自体が返らないときは、有効なコンテキストとログイン状態を先に確認します。権限を広げて解決しようとすると原因の切り分けが難しくなります。

参考資料 · [kubernetes.io](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)

関連記事 · [Kubernetes Secret 更新後に環境変数が古いままになる理由](/p/k8s-secret-management-pod-environment/)
