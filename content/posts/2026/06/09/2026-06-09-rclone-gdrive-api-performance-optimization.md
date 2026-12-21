---
slug: "rclone-gdrive-api-performance-optimization"
date: 2026-06-09T10:06:47+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "rclone の照合が成功しても転送先に余分なファイルがある理由"
description: "バックアップに必要なファイルがすべてあることと、二つのフォルダーの内容が一致することは別です。Google Drive の小さな検証用フォルダーで違いを確認します。"
tags: ["Backup"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/rclone/", "/tags/rclone/page/1/"]
---

バックアップに必要なファイルがすべてあることと、二つのフォルダーの内容が一致することは別です。Google Drive の小さな検証用フォルダーで違いを確認します。

## 転送先だけにファイルを 1 件残す

両方に同じ a.txt、転送先だけに old.txt を置いた例です。remote は設定済みの接続名です。両コマンドとも照合用で、同期や削除は行いません。

```bash
rclone check ./sample remote:sample --one-way
rclone check ./sample remote:sample
```

## 差分の意味を読む

最初の照合では転送先だけにある old.txt を無視します。次の照合では差分として現れます。古い版を残す運用なら、差分そのものが失敗とは限りません。

共通のハッシュが使えないときは、サイズが同じというだけでは内容の一致を保証できません。小さな対象に限って --download の利用を検討し、通信量を見積もります。

API 制限で途中終了したら、差分件数と読み取りエラーを分けて記録します。読めなかった項目を消失とみなして削除操作に進まないでください。

参考資料 · [rclone.org](https://rclone.org/commands/rclone_check/)

関連記事 · [restic の追記専用バックアップから1ファイルを復元して確かめる](/p/restic-rest-server-append-only-backup/)
