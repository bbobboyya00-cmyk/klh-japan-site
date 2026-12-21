---
title: "cron でだけ command not found が出るときの PATH の調べ方"
slug: "linux-crontab-schedule-troubleshooting"
date: 2026-09-19T10:12:59+09:00
draft: false
image: ""
description: "一時ディレクトリに作った同じコマンドで、終了コードが 127 から 0 に変わる条件を比べます。"
categories: ["Linux System Admin"]
tags: ["Cron", "Linux", "Process"]
author: "K-Life Hack"
lastmod: 2026-12-19T06:00:00+09:00
aliases: ["/tags/path/", "/tags/path/page/1/"]
---

端末では動くのに、定時実行で `not found` と出たら、最初に調べるのは「どのディレクトリからコマンドを探したか」です。時刻の指定を直しても、起動済みのシェルがコマンドを見つけられない問題は残ります。

## cron の設定を変えずに再現する

下のコードをファイルに保存して `sh` で実行します。Debian 13 の一時環境で確認しました。cron デーモン自体は起動せず、環境変数を空にしたシェルで検索パスだけを変えています。

```sh
set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
mkdir "$d/bin"
printf '%s\n' '#!/bin/sh' 'echo built' > "$d/bin/build-note"
chmod 700 "$d/bin/build-note"
for p in /usr/bin:/bin "$d/bin:/usr/bin:/bin"; do
    rc=0
    env -i PATH="$p" /bin/sh -c 'build-note' 2>"$d/error" || rc=$?
    echo "exit=$rc"
    cat "$d/error"
done
```

```text
exit=127
/bin/sh: 1: build-note: not found
built
exit=0
```

最初は検索先に一時ディレクトリがないため、シェルが 127 を返します。2回目は同じファイルを見つけて正常に終了します。この間、実行権限は変えていません。

## 実際のジョブで確かめる

ユーザー用の `crontab -e` では、例えば次の行は毎日 03:15 に起動します。パスは実際の配置に合わせてください。ログの保存先に書き込めることも先に確認します。

```text
15 3 * * * /home/k/bin/build-note >> /home/k/build-note.log 2>&1
```

- ログに 127 が出る場合は、スクリプト内部で呼ぶコマンドも確認します。親だけを絶対パスにしても子の検索先は変わりません。
- 実行記録がない場合は、登録したユーザーと日時を確認します。システム用の /etc/crontab には時刻とコマンドの間にユーザー欄が必要です。
- 入力ファイルだけが見つからない場合は、作業ディレクトリを確認します。PATH はデータファイルの相対パスを解決しません。

[Debian の crontab(5)](https://manpages.debian.org/trixie/cron/crontab.5.en.html) · [SSH と定時実行の違い](/p/crontab-ssh-script-silent-failure/)
