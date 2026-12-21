---
slug: "docker-compose-to-kubernetes-migration-strategy"
date: 2026-07-11T10:06:07+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Migrating from Compose: should a database outage restart the application?"
description: "Restarting every pod during a database outage can concentrate reconnects. Design two independent decisions before moving a Compose service."
tags: ["Docker", "Docker-Compose", "Kubernetes"]
lastmod: 2026-12-19T18:15:00+09:00
---

Restarting every pod during a database outage can concentrate reconnects. Design two independent decisions before moving a Compose service.

## Enumerate four states

Assume every request needs the database and the application reconnects automatically. Generate a decision table with Python.

```python
import itertools
for process_ok, db_ok in itertools.product([True, False], repeat=2):
    print(process_ok, db_ok, "ready", process_ok and db_ok,
          "live", process_ok)
```

```text
True True ready True live True
True False ready False live True
False True ready False live False
False False ready False live False
```

## Inspect the second row

When only the database fails, ready is false while live remains true. The goal is to withdraw normal traffic while retaining the process.

Simulate dependency failure in staging and track readiness and restart counts separately. Verify reconnection and return to readiness after recovery.

For cached responses this model can withdraw too much capacity. Evaluate a startup probe separately for slow initialization.

Further reading · [kubernetes.io](https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/)

Related guide · [PostgreSQL is running but the first application connection fails](/en/p/docker-compose-postgres-healthcheck-readiness/)
