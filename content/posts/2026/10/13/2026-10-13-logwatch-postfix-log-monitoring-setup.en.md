---
slug: "logwatch-postfix-log-monitoring-setup"
date: 2026-10-13T10:14:12+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Logwatch mail is missing: separate generation from delivery"
description: "Generate a report locally for the same interval. If it contains entries, trace the Postfix queue ID and delivery result. Check the recipient before retransmitting sensitive log material."
tags: ["Cron", "Linux", "Monitoring", "Logging"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/logwatch/", "/tags/logwatch/page/1/", "/tags/postfix/", "/tags/postfix/page/1/", "/tags/syslog/", "/tags/syslog/page/1/"]
---

Before changing the mail relay, confirm that Logwatch produced a report for the intended interval. A job running at 07:15 with a range of today can omit last night’s incident entirely.

## Generate without requesting delivery

This example assumes a Debian-family machine with Logwatch and Postfix. Use the scheduled account with the required log access. Inspect output locally because it can contain addresses and hostnames.

```bash
command -v logwatch
logwatch --range yesterday --detail low --output stdout
postqueue -p
```

- Missing entries in the report point to dates, time zones, log rotation, service selection or permissions. Changing delivery settings cannot recover them.
- For a good report, distinguish Logwatch sending with `--output mail` from cron mailing captured output. The latter depends on `MAILTO`, redirection and a working mail transport.
- A Postfix queue entry supplies an ID to follow through delivery logs. An empty queue can mean that mail was handed off earlier or that nothing was submitted.

## One extra field depends on the schedule location

These illustrate the two formats. Do not install both. Replace `reportuser` with a real authorized user and confirm the binary path first.

```text
# user crontab (crontab -e)
15 7 * * * /usr/sbin/logwatch --range yesterday --output stdout

# /etc/cron.d/ example
15 7 * * * reportuser /usr/sbin/logwatch --range yesterday --output stdout
```

A username in a personal crontab becomes part of the command. A file under `/etc/cron.d/` needs the username field. Check the history of any packaged daily job before introducing another schedule.

## References and next steps

- [Debian · logwatch](https://manpages.debian.org/trixie/logwatch/logwatch.8.en.html)
- [Debian · crontab](https://manpages.debian.org/trixie/cron/crontab.5.en.html)
- [Postfix · postqueue](https://manpages.debian.org/stable/postfix/postqueue.1.en.html)
- [Why a scheduled command exits with status 127](/en/p/linux-crontab-schedule-troubleshooting/)
- [The first Monday of the month in Debian cron](/en/p/debian-crontab-system-administration-ops/)
