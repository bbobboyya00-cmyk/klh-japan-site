---
title: "毎月第1月曜日にだけ実行するには？ Debian cron の日と曜日"
slug: "debian-crontab-system-administration-ops"
date: "2026-05-21T09:07:16+09:00"
lastmod: "2026-12-19T07:35:00+09:00"
draft: false
image: ""
description: "2026年12月を例に、1日または月曜日という条件と第1月曜日を比較します。"
categories: ["Linux System Admin"]
tags: ["Cron"]
author: "K-Life Hack"
aliases: ["/tags/debian/", "/tags/debian/page/1/", "/tags/scheduling/", "/tags/scheduling/page/1/"]
---

`0 9 1 * 1` で第1月曜日だけを指定したつもりでも、Debian の cron では月初と毎週月曜日に起動します。日と曜日の両方を限定すると、そのどちらかが一致した日に実行されるためです。

## 12月のカレンダーで確かめる

Python 3.12.16 で候補日を計算しました。cron デーモンの実行ログではありません。Python の `weekday()` で月曜日は 0、ここで使う cron の曜日欄では 1 です。

```python
from datetime import date
days = [date(2026, 12, i) for i in range(1, 32)]
print([d.day for d in days if d.day == 1 or d.weekday() == 0])
print([d.day for d in days if d.day <= 7 and d.weekday() == 0])
```

```text
[1, 7, 14, 21, 28]
[7]
```

12月1日は火曜日です。最初の行には1日とすべての月曜日が入り、2行目には7日だけが残ります。

## 月曜日に起動してスクリプトで日付を絞る

ユーザーの crontab に書く例です。実際のスクリプトの場所に置き換えてください。

```text
0 9 * * 1 /bin/sh /home/k/bin/first-monday.sh
```

`first-monday.sh` の例です。日付の書式を別ファイルに置くと、crontab がパーセント記号を特別扱いする問題も避けられます。

```sh
set -eu
day=$(date +%d)
case "$day" in
    0[1-7]) echo "first Monday" ;;
esac
```

このスクリプトは曜日の判定を cron に任せています。手動実行すると1日から7日までのどの日でも表示します。スケジュールとスクリプトで同じタイムゾーンを使い、まずは表示だけで対象日を確認します。

[処理が重なる場合の確認](/p/cron-flock-overlap-exit-code/)

[Debian crontab(5)](https://manpages.debian.org/trixie/cron/crontab.5.en.html)
