---
title: "restic の追記専用バックアップから1ファイルを復元して確かめる"
slug: "restic-rest-server-append-only-backup"
date: 2026-11-27T10:34:44+09:00
draft: false
image: ""
description: "テスト専用リポジトリで、保存した時点の内容と復元先を照合する手順。"
categories: ["Linux System Admin"]
tags: ["Backup"]
author: "K-Life Hack"
lastmod: 2026-12-19T06:00:00+09:00
aliases: ["/tags/restic/", "/tags/restic/page/1/"]
---

バックアップの終了コードだけでは、障害時に必要な内容を取り出せるかは分かりません。追記専用の rest-server を使っている場合も、復元のテストは別に行います。

## 準備

以下は手順例です。空の検証用リポジトリを初期化し、接続先とパスワードファイルを設定した同じシェルで実行します。実データには接続しないでください。復元には読み取り権限も必要です。
```sh
set -eu
work=$(mktemp -d)
mkdir "$work/source"
printf 'snapshot-A\n' > "$work/source/marker.txt"
restic backup --tag restore-probe "$work/source"
restic snapshots --tag restore-probe
```

一覧の時刻、ホスト、パスを照合し、今回の ID を変数 `snapshot` に設定します。別のジョブが後から動くことがあるので、ここでは latest を使いません。

## 元のファイルを書き換えた後で比較する

```sh
printf 'changed\n' > "$work/source/marker.txt"
restic restore "$snapshot" --target "$work/recovered"
printf 'snapshot-A\n' | cmp - "$work/recovered$work/source/marker.txt"
```

cmp が無出力で終了コード 0 なら、変更前の内容と一致します。ファイルが見つからない場合は `restic ls "$snapshot"` で保存されたパスを調べます。復元時に指定したディレクトリの下に元の階層ができます。

この比較で確認できるのは1ファイルの復元です。削除制限はサーバーの起動設定と権限から別途確認してください。データベースの場合は論理バックアップを隔離環境に読み込み、行数や整合性も確認します。

[restic の復元手順](https://restic.readthedocs.io/en/stable/050_restore.html) · [rest-server](https://github.com/restic/rest-server)
