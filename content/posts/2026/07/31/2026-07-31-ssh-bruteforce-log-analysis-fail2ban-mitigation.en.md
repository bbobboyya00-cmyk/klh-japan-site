---
slug: "ssh-bruteforce-log-analysis-fail2ban-mitigation"
date: 2026-07-31T10:03:38+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Why Fail2ban misses an SSH authentication failure"
description: "Use an existing sanitized log sample to check timestamps, backend selection and filter matching. There is no need to generate live authentication failures."
tags: ["Linux", "SSH", "Logging", "Authentication"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/fail2ban/", "/tags/fail2ban/page/1/"]
---

Three failed SSH logins and an empty ban list can be consistent. Separate lines written by sshd, lines matched by the filter and matches for a single source within the active window.

## Read the running jail

On a test machine you administer, replace `sshd` with the jail name from the first listing. Runtime values can differ from the last file edited. Keep real addresses out of shared logs.

```bash
fail2ban-client status
fail2ban-client status sshd
fail2ban-client get sshd maxretry
fail2ban-client get sshd findtime
fail2ban-client get sshd ignoreip
```

## Count a synthetic sequence

Assume `maxretry=5` and `findtime=600` seconds. Each timestamp is one matching event for the same non-exempt source.

| Failures for one source | In window at last event | Interpretation |
| --- | --- | --- |
| 10:00, 10:02, 10:04 | 3 | Below the threshold |
| Those three plus 10:05 and 10:06 | 5 | Inspect the ban action |
| 10:00, 10:02, 10:04, 10:05, 10:11 | 4 | 10:00 has expired |

Each row is an independent example. A jail-wide total cannot stand in for this per-source count. There is no need to generate login failures against a live server.

## Separate ingestion, matching and action

For file monitoring, check `fail2ban-client get sshd logpath`. For the systemd backend compare `fail2ban-client get sshd journalmatch` with the unit recorded by the journal.

Use `fail2ban-regex sample.log sshd` on a sanitized copy to test the stock filter. A customized jail may differ. If matching works, inspect exemptions, timestamp interpretation, ban expiry and action errors before changing any access settings.

## References and next steps

- [Fail2ban · jail.conf](https://manpages.debian.org/trixie/fail2ban/jail.conf.5.en.html)
- [Fail2ban · client](https://manpages.debian.org/trixie/fail2ban/fail2ban-client.1.en.html)
- [When an auditd record exists locally but not at the receiver](/en/p/linux-process-audit-rsyslog-implementation/)
