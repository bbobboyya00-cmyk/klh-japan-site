---
slug: "rsync-cron-linux-backup-automation"
date: 2026-06-11T10:16:07+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "rsync の末尾の / でバックアップ先が一段深くなる理由"
description: "定期実行の設定を変えた後、復元先に同じ名前のフォルダーが二重にできたら、まず転送元の末尾を見ます。"
tags: ["Cron", "Backup"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/rsync/", "/tags/rsync/page/1/"]
---

定期実行の設定を変えた後、復元先に同じ名前のフォルダーが二重にできたら、まず転送元の末尾を見ます。

## ドライランで比べる

source に report.txt が一つあり、backup は既に存在する空のディレクトリとします。-n で変更せず、-i で対象を表示します。

```bash
rsync -ani ./source/ ./backup/
rsync -ani ./source ./backup/
```

## 復元時に使うパスから選ぶ

上は backup/report.txt、下は backup/source/report.txt が想定されます。既存の同名ファイルがある場合は表示が変わるので、比較には空の検証先を使います。

cron へ移す前に両方を絶対パスに置き換え、同じ利用者で再度ドライランします。外部ディスクなら意図したマウント先かも確認します。

同期だけでは上書き前の版を取り戻せません。少なくとも一つのファイルを別の空き場所へ戻し、内容と所有者を確認してください。

参考資料 · [download.samba.org](https://download.samba.org/pub/rsync/rsync.1)

関連記事 · [rclone の照合が成功しても転送先に余分なファイルがある理由](/p/rclone-gdrive-api-performance-optimization/)
