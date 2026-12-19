---
slug: "immich-windows-tailscale-upload-optimization"
date: 2026-05-21T17:43:23+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Where did Immich store an upload on Windows?"
description: "If the expected Windows folder stays empty after an upload, check whether the server can display the original asset first."
tags: ["Immich", "Docker", "WSL2"]
lastmod: 2026-12-19T18:15:00+09:00
---

If the expected Windows folder stays empty after an upload, check whether the server can display the original asset first.

## Identify the container mount

For Docker Desktop with WSL2, run this from the Compose directory and replace immich_server with the actual container name.

```bash
docker compose ps
docker inspect --format '{{range .Mounts}}{{println .Destination .Type}}{{end}}' immich_server
```

## Distinguish a bind mount from a volume

For a bind mount, compare the host path with the Compose project actually launched. Windows and WSL sessions may have selected different configuration files.

A volume lives in Docker-managed storage. An empty Explorer folder does not show that the asset was lost. Leave volumes intact.

If the server also lacks the file, compare a small test image over the LAN and the remote path. Record time and route without attaching personal images or location data.

Further reading · [docs.docker.com](https://docs.docker.com/reference/cli/docker/container/inspect/)

Related guide · [Docker pulled a new image but the old page remains](/en/p/docker-image-orchestration-and-persistence/)
