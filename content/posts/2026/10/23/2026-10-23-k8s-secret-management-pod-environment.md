---
slug: "k8s-secret-management-pod-environment"
date: 2026-10-23T10:30:20+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Kubernetes Secret 更新後に環境変数が古いままになる理由"
description: "Secret を変更した時刻と、値を読み込んだコンテナの起動時刻を比較します。まず、環境変数として渡しているのかファイルとして渡しているのかを確認します。"
tags: ["Kubernetes", "Access-Control", "Configuration"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/secret/", "/tags/secret/page/1/"]
---

Secret を変更した時刻と、値を読み込んだコンテナの起動時刻を比較します。まず、環境変数として渡しているのかファイルとして渡しているのかを確認します。

## 値を出さずに参照名を確認する

読み取り権限がある検証環境での例です。2 行目は env の個別参照だけを表示します。名前や Pod は環境に合わせて変更します。

```bash
kubectl -n demo get secret app-config -o name
kubectl -n demo get pod web -o jsonpath='{.spec.containers[*].env[*].valueFrom.secretKeyRef.name}'
```

## 結果が空だったら

envFrom とボリュームの設定も確認します。空の出力だけで参照がないとは判断できません。

環境変数は起動時に渡されるため、既存コンテナには更新が届きません。検証用の新しいコンテナで接続結果を確かめてから、段階的な切り替えを計画します。

通常のボリュームでは更新に時間差があり、アプリ側の再読み込みも必要な場合があります。subPath のマウントは自動更新の対象外です。値そのものをログに残さず、疎通結果を比較します。

参考資料 · [kubernetes.io](https://kubernetes.io/docs/concepts/configuration/secret/)

関連記事 · [Pod を作り直した後、設定とデータはどこに残るか](/p/k8s-config-persistence-strategy/)
