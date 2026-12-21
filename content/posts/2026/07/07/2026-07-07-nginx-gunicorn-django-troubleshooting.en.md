---
slug: "nginx-gunicorn-django-troubleshooting"
date: 2026-07-07T10:33:06+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Django 502: do NGINX and Gunicorn agree on the upstream?"
description: "Before changing Django settings, locate the port or socket that NGINX expects Gunicorn to provide."
tags: ["Python", "NGINX", "Reverse-Proxy", "HTTP", "Process"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/django/", "/tags/django/page/1/", "/tags/gunicorn/", "/tags/gunicorn/page/1/"]
---

Before changing Django settings, locate the port or socket that NGINX expects Gunicorn to provide.

## Identify the listener type

Assume systemd and a shared host. Substitute the real unit name and use authorized access for the configuration test.

```bash
sudo nginx -t
systemctl is-active gunicorn
ss -ltn
ss -lx
```

## Use the upstream error to choose the next step

For connection refused, match address and port against the TCP list. With separate containers, check which namespace owns localhost.

For a Unix socket, check the path on missing-file errors. For access denial, inspect parent search permissions and the socket group without widening access to the whole home directory.

For an application 500 after connection, inspect the matching application log. Keep development servers and debug pages private.

Further reading · [docs.djangoproject.com](https://docs.djangoproject.com/en/stable/howto/deployment/checklist/)

Related guide · [Which path reaches Kong, /items or /api/items?](/en/p/ubuntu-nginx-kong-reverse-proxy/)
