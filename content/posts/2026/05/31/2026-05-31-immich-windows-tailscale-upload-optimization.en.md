---
slug: "immich-windows-tailscale-upload-optimization"
date: 2026-05-21T17:43:23+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Where did Immich store an upload on Windows?"
description: "If the expected Windows folder stays empty after an upload, check whether the server can display the original asset first."
tags: ["Docker", "Docker-Compose", "Storage"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/immich/", "/tags/immich/page/1/", "/tags/wsl2/", "/tags/wsl2/page/1/"]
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

## Distinguish asset storage from database storage

The first listing cannot show the host-side location. Run the next check locally. Avoid publishing the output because paths may identify users.

```bash
docker inspect --format '{{range .Mounts}}{{println .Destination .Source .Name}}{{end}}' immich_server
```

`Destination` is inside the container. `Source` is the path seen by the Docker daemon. A Linux path under Docker Desktop does not imply that replacing its prefix with a Windows drive letter will locate the files. For a named volume, compare `Name` with the Compose definition.

Database storage and asset storage are separate. Before moving anything, verify a download of one original asset and plan recovery of both the database and the files. Moving individual assets directly can break the application’s references.

Further reading · [docs.docker.com](https://docs.docker.com/reference/cli/docker/container/inspect/)

Related guide · [Docker pulled a new image but the old page remains](/en/p/docker-image-orchestration-and-persistence/)
