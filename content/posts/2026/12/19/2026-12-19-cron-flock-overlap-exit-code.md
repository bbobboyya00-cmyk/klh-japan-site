---
title: "cron が二重に動いたら？ flock の終了コード 75 を使って見分ける"
slug: "cron-flock-overlap-exit-code"
date: "2026-12-19T07:00:00+09:00"
lastmod: "2026-12-19T07:35:00+09:00"
draft: false
image: ""
description: "ロック中と解放後を1本のシェルスクリプトで比較します。sleep も本番ジョブの変更も不要です。"
categories: ["Linux System Admin"]
tags: ["Cron", "Linux", "Process"]
author: "K-Life Hack"
aliases: ["/tags/flock/", "/tags/flock/page/1/"]
---

5分ごとのビルドに8分かかると、前の処理が終わる前に次の処理が始まります。最新の状態を作り直すだけなら、重なった回を1回見送る方法があります。各回の処理が必要なら、キューに保存する方が適しています。

## 競合を確実に作る

Debian 13、util-linux 2.41.5 で次のコードをファイルに保存し、`sh lock.sh` で実行しました。サブシェルがファイル記述子9でロックを持っている間と、サブシェルを抜けた後に同じ関数を呼びます。

```sh
set -eu
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
lock="$dir/run.lock"
try_job() {
    rc=0
    flock -n -E 75 "$lock" sh -c 'echo run' || rc=$?
    printf 'exit=%s\n' "$rc"
}
(
    flock -x 9
    try_job
) 9>"$lock"
try_job
```

```text
exit=75
run
exit=0
```

最初の呼び出しは `-n` 指定のため待ちません。競合時に返す値として `-E 75` を選んだので、75 が出て `run` は出ません。2回目は同じファイルが残っているのに実行されます。ファイルがあることと、プロセスがロックを保持していることは別です。

## 定期処理に組み込むときの違い

実験では一時ディレクトリを使いました。本番ではすべての起動元が同じファイルを開く必要があります。以下はジョブ用ユーザーに書き込み権限がある専用ディレクトリを用意した場合の例です。

```text
*/5 * * * * /usr/bin/flock -n -E 75 /home/k/run/build.lock /home/k/bin/build
```

実行中にロックファイルを消すと、次の起動が別のファイルを開いてしまいます。競合時の対策として削除しないでください。手動実行も同じラッパーを通します。

## 75 が出ても競合とは限らない

子コマンドが自分で75を返すと区別できません。ビルド処理の先頭で開始を記録し、終了コードと組み合わせて判断します。複数ホストやネットワークファイルシステムでは同じ結果を前提にせず、利用環境で確認してください。

[定時実行でコマンドが見つからない場合](/p/linux-crontab-schedule-troubleshooting/)

[flock(1) · util-linux](https://man7.org/linux/man-pages/man1/flock.1.html)
