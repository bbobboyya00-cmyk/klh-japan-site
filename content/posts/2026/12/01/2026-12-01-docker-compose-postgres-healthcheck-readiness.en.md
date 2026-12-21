---
slug: "docker-compose-postgres-healthcheck-readiness"
date: 2026-12-01T10:24:25+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "PostgreSQL is running but the first application connection fails"
description: "For a startup-only failure in Compose, record three times separately. The container starts, PostgreSQL accepts connections, and the application completes initialization."
tags: ["Docker", "Docker-Compose", "PostgreSQL"]
lastmod: 2026-12-19T18:15:00+09:00
---

For a startup-only failure in Compose, record three times separately. The container starts, PostgreSQL accepts connections, and the application completes initialization.

## Start inside the database container

This assumes a service named db and an image containing pg_isready. Inspect logs privately and omit credentials from any report.

```bash
docker compose ps
docker compose exec -T db pg_isready
docker compose logs --tail=20 db
```

## Decide which event to wait for

If the first attempt precedes readiness, define a database healthcheck and use condition: service_healthy under the application dependency.

A local readiness probe does not test application DNS or credentials. Check whether the application points to localhost and whether both services share a network.

A missing table after login points to migration ordering. Reconnecting after a runtime restart is another separate concern. A longer startup sleep addresses neither.

Further reading · [docs.docker.com](https://docs.docker.com/compose/how-tos/startup-order/)

Related guide · [Why api works and localhost fails inside Docker Compose](/en/p/docker-compose-networking-service-discovery/)
