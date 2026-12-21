---
slug: "docker-compose-networking-service-discovery"
date: 2026-06-19T10:16:44+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Why api works and localhost fails inside Docker Compose"
description: "In a normal Compose network, localhost points to the calling container. Try a service name without publishing any host ports."
tags: ["Docker", "Docker-Compose", "Networking"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/dns/", "/tags/dns/page/1/"]
---

In a normal Compose network, localhost points to the calling container. Try a service name without publishing any host ports.

## Set up a disposable network

Save this as compose.yaml in a new test directory. Use Compose v2 with access to the example images.

```yaml
services:
  app:
    image: alpine:3.20
    command: ["sleep", "300"]
    networks: [back]
  api:
    image: nginx:alpine
    networks: [back]
networks:
  back: {}
```

## Compare two destinations within five minutes

After `docker compose up -d`, wait for api to start. Run `docker compose exec app wget -qO- http://api/` and look for the NGINX page.

Repeat with http://localhost/. The app container only runs sleep, so it cannot serve that page. Check network membership if name lookup fails.

The app exits after five minutes. Run `docker compose down` from the same disposable project to clean up its containers and network.

Further reading · [docs.docker.com](https://docs.docker.com/compose/how-tos/networking/)

Related guide · [When NGINX can reach the frontend but not the API in Docker](/en/p/nginx-reverse-proxy-docker-multi-tier/)
