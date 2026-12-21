---
slug: "keycloak-postgres-backup-dr-automation"
date: 2026-11-21T10:14:56+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Keycloak の復旧訓練で PostgreSQL のダンプをどう点検するか"
description: "夜間バックアップのファイルが存在しても、ログインできる状態まで戻せるかは別の問題です。訓練を始める前に、成功条件を三つに分けます。"
tags: ["PostgreSQL", "Backup", "Authentication"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/keycloak/", "/tags/keycloak/page/1/"]
---

夜間バックアップのファイルが存在しても、ログインできる状態まで戻せるかは別の問題です。訓練を始める前に、成功条件を三つに分けます。

## まず中身の一覧を読む

自分で管理する pg_dump のカスタム形式の例です。平文 SQL にはこのコマンドは使えません。出力には内部の名前が含まれるので公開しません。

```bash
pg_restore --list keycloak.dump
```

## 一覧、復元、ログインを別々に記録する

一覧では対象スキーマとテーブルデータの項目を確認します。目次が読めても、全データの読み取りや制約の再作成が成功するとは限りません。

次は隔離した空の検証用 DB で復元訓練を行います。復元元の版、対象の版、ロール、拡張機能、最初のエラーを記録します。本番 DB は使いません。

同じ構成の検証用 Keycloak からテスト用アカウントで認証し、必要なロールが付くかを確認します。外部への通知を止め、バックアップ時点と復旧に要した時間を別々に残します。

参考資料 · [www.postgresql.org](https://www.postgresql.org/docs/current/app-pgrestore.html)

関連記事 · [restic の追記専用バックアップから1ファイルを復元して確かめる](/p/restic-rest-server-append-only-backup/)
