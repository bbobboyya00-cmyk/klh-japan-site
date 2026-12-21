---
title: "Nginx still serves traffic after a failed reload. Should you restart it?"
slug: "systemd-nginx-auto-restart-slack-notification"
date: "2026-12-17T10:54:03+09:00"
lastmod: "2026-12-19T07:35:00+09:00"
draft: false
image: ""
description: "Check service state, the selected configuration and the changed HTTP route before interrupting a running master."
categories: ["Linux System Admin"]
tags: ["Linux", "NGINX"]
author: "K-Life Hack"
aliases: ["/tags/systemd/", "/tags/systemd/page/1/"]
---

An upstream name fails to resolve during a configuration change, yet the site still responds. Restarting immediately can take down the process that is keeping the old routes available.

## Separate startup from reload

At initial startup, a configuration failure can prevent the new server from handling requests. A running Nginx master receiving HUP can keep its previous configuration if applying the new one fails. A working home page therefore tells you little about the route you changed.

## Collect observations before changing state

These examples assume a systemd unit called nginx. They do not stop the service. Remove internal names and environment values before sharing the output.

```sh
systemctl show nginx -p ActiveState -p SubState -p Result -p NRestarts
systemctl cat nginx
journalctl -u nginx --since "30 minutes ago" --no-pager
```

| Observation | Next check |
| --- | --- |
| Active, only the old route works | Compare the reload timestamp with errors and the configuration selected by the unit |
| Failed, repeated name resolution errors | Check upstream spelling, resolution in the service environment and dependency startup order |
| Active, one URL returns 502 | Compare the error log with the upstream listener at the same time |

## Check the candidate configuration

Read `systemctl cat nginx` for a custom configuration path. For a default installation, `sudo nginx -t` checks syntax and access to referenced files. If it fails, correct the change or restore the saved configuration and test again. Only after that check passes, follow your reload procedure and verify both an existing route and the changed route against the expected content.

## Decide when to send a recovery notification

`Restart=on-failure` reacts to service failure. It cannot detect a healthy process still serving the old configuration. If you send Slack alerts, distinguish a process start from a verified response on the intended route. These are diagnostic steps, with no claim of a live incident or delivered notification.

[NGINX · Controlling nginx](https://nginx.org/en/docs/control.html)
 · [systemd.service](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html)
