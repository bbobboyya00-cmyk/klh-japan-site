---
slug: "docker-image-orchestration-and-persistence"
date: 2026-06-10T10:06:47+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Docker pulled a new image but the old page remains"
description: "Moving a tag does not rewrite a running container. Compare the local image, the running container and the mounted paths."
tags: ["Docker", "Storage"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/images/", "/tags/images/page/1/", "/tags/volumes/", "/tags/volumes/page/1/"]
---

Moving a tag does not rewrite a running container. Compare the local image, the running container and the mounted paths.

## Compare local IDs on one host

Substitute the actual local tag and container name for app:stable and web. Use one Docker context throughout.

```bash
docker image inspect --format '{{.Id}}' app:stable
docker inspect --format '{{.Image}}' web
docker inspect --format '{{range .Mounts}}{{println .Type .Destination}}{{end}}' web
```

## If the identifiers match but content differs

Different IDs mean the local tag and the image used to create the container differ. Locate persistent data before planning replacement.

When IDs agree, inspect mounts over the serving directory. A mount can mask files included in the image.

If mounts are consistent, compare replicas and browser caching. This investigation does not require deleting a volume.

Further reading · [docs.docker.com](https://docs.docker.com/reference/cli/docker/container/inspect/)

Related guide · [Next.js CI: why BuildKit reruns npm ci after a text edit](/en/p/nextjs-buildkit-registry-cache-optimization/)
