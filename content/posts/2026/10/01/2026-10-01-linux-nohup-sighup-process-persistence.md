---
slug: "linux-nohup-sighup-process-persistence"
date: 2026-10-01T10:14:28+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "nohup で起動した処理のログが見つからないとき"
description: "端末を閉じる前に、標準出力と標準エラーの行き先を別々に確認します。& は処理をバックグラウンドに回しますが、異常終了後の再起動は行いません。"
tags: ["Linux", "Logging", "Process"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/nohup/", "/tags/nohup/page/1/", "/tags/sighup/", "/tags/sighup/page/1/", "/tags/linux-process/", "/tags/linux-process/page/1/"]
---

`nohup.out` がない場合は、まず起動コマンドで `>` と `2>&1` が並ぶ順序を確認します。すでにファイルを指定した出力は、GNU nohup が端末向けの出力として扱う対象から外れます。

## 2行だけ書くプロセスで試す

Bash 5.2.37、GNU coreutils 9.7 で確認しました。以下を `logs.sh` に保存し、`bash logs.sh` で実行します。作業場所を変えるので、対話中のシェルに直接貼り付けないでください。

```bash
set -eu
d=$(mktemp -d)
cd "$d"
nohup sh -c 'echo out; echo err >&2' </dev/null >both.log 2>&1 &
first=$!
wait "$first"
( nohup sh -c 'echo out; echo err >&2' </dev/null 2>&1 >only.log ) >original.log
for f in both.log only.log original.log; do
    echo "[$f]"
    cat "$f"
done
```

1回目はバックグラウンドで実行し、`wait` で終了後に読みます。2回目は、もともとの標準出力を括弧の外で `original.log` に接続し、行き先の差を見えるようにしました。

```text
[both.log]
out
err
[only.log]
out
[original.log]
err
```

## 標準エラーがどこで分かれたか

| 指定順 | `2>&1` を処理した瞬間の出力先 | エラーの保存先 |
| --- | --- | --- |
| `>both.log 2>&1` | both.log | both.log |
| `2>&1 >only.log` | original.log | original.log |

`2>&1` はその時点の標準出力を複製します。後で標準出力を変更しても、複製先は追従しません。端末に直接つないだ場合は nohup 自身の端末判定も働くので、この実験では両方をファイルに固定しました。

## 実際のジョブを再実行する前に

Linux で対象がまだ動いていれば、自分のプロセスの PID を確認して `readlink /proc/PID/fd/1` と `readlink /proc/PID/fd/2` を比較します。`pipe:` ならログ収集側を確認します。ファイル名の末尾が `(deleted)` なら、ローテーション後も古いファイルを開いている可能性があります。

`>` は既存ファイルを切り詰めます。証拠を残すには再起動前に現在のログを保全し、追記したい場合は `>>` を検討します。nohup 自体に再起動機能はありません。

## 参考資料と次の手順

- [Bash · REDIRECTION](https://man7.org/linux/man-pages/man1/bash.1.html)
- [GNU coreutils · nohup](https://man7.org/linux/man-pages/man1/nohup.1.html)
- [cron で入力ファイルだけ見つからないときの作業ディレクトリ](/p/crontab-ssh-script-silent-failure/)
