---
slug: "ubuntu-letsencrypt-apache-ssl"
date: 2026-06-07T10:06:30+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Check existing Certbot schedules before adding a second one on Ubuntu"
description: "Before adding a cron entry for an Apache certificate, identify which scheduler already starts the renewal process."
tags: ["Cron", "Certbot", "Apache", "TLS"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/ubuntu/", "/tags/ubuntu/page/1/"]
---

Before adding a cron entry for an Apache certificate, identify which scheduler already starts the renewal process.

## Separate the timer from the service history

This example assumes systemd. Adapt the unit names to the first listing. Snap deployments may use different names.

```bash
systemctl list-timers --all | grep -i certbot
systemctl status certbot.timer --no-pager
journalctl -u certbot.service -n 20 --no-pager
```

## A next run is not a renewal result

NEXT is the scheduled activation. Check the service log for the previous outcome. A successful run may find nothing due for renewal.

If no timer appears, check the installation method and system cron entries. A single user crontab is only one view.

For an Apache reload after successful renewal, inspect the deploy hook. Verify the externally served expiry separately from the activation time.

Further reading · [eff-certbot.readthedocs.io](https://eff-certbot.readthedocs.io/en/stable/using.html)

Related guide · [Certbot renewed on EC2, but visitors still see the old certificate](/en/p/aws-ec2-certbot-ssl-setup/)
