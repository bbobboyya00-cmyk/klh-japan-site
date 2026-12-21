---
title: "The first Monday of the month in Debian cron"
slug: "debian-crontab-system-administration-ops"
date: "2026-05-21T09:05:45+09:00"
lastmod: "2026-12-19T07:35:00+09:00"
draft: false
image: ""
description: "Use a December 2026 calendar to see why restricting both day fields runs a job more often than expected."
categories: ["Linux System Admin"]
tags: ["Cron"]
author: "K-Life Hack"
aliases: ["/tags/debian/", "/tags/debian/page/1/", "/tags/scheduling/", "/tags/scheduling/page/1/"]
---

In Debian cron, `0 9 1 * 1` selects the first day of the month and every Monday. When both day fields are restricted, a match in either field is enough.

## Compare the calendar dates

This Python 3.12.16 calculation models the two rules. It does not run the daemon. Python numbers Monday as 0 in `weekday()`, while this cron expression uses 1.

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

December 1 is a Tuesday. The first row includes that Tuesday and four Mondays. Only the 7th is a Monday within the first seven days.

## Schedule Mondays and check the date separately

An example user crontab entry calls a shell script. Replace the path with your own.

```text
0 9 * * 1 /bin/sh /home/k/bin/first-monday.sh
```

Keeping the date format in the script also avoids special handling of percent signs in a crontab command.

```sh
set -eu
day=$(date +%d)
case "$day" in
    0[1-7]) echo "first Monday" ;;
esac
```

The script relies on cron to select Mondays. If run manually it prints on any of the first seven days. Keep the scheduler and script in the same time zone and verify the marker before adding real work.

[Check for overlapping runs](/en/p/cron-flock-overlap-exit-code/)

[Debian crontab(5)](https://manpages.debian.org/trixie/cron/crontab.5.en.html)
