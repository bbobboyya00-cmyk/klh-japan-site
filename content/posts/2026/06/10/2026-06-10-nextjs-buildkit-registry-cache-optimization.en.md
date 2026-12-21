---
title: "Next.js CI: why BuildKit reruns npm ci after a text edit"
slug: "nextjs-buildkit-registry-cache-optimization"
date: 2026-06-10T14:07:51+09:00
draft: false
image: ""
description: "Find the first cache miss when changing a button label triggers a dependency installation."
categories: ["DevOps Logistics"]
tags: ["Docker", "BuildKit"]
author: "K-Life Hack"
lastmod: 2026-12-19T17:55:00+09:00
aliases: ["/tags/next.js/", "/tags/next.js/page/1/"]
---

Before adding another registry, identify the first step that stopped reusing cached work. A label change can invalidate the installation layer even when the lockfile stays identical.

## Compare two copy orders

These are labeled Dockerfile excerpts for one npm project with the same base image and working directory.

```text
A  COPY . .
   RUN npm ci
   RUN npm run build

B  COPY package.json package-lock.json ./
   RUN npm ci
   COPY . .
   RUN npm run build
```

In A, the first copy includes the UI edit. B delays that input until after installation. B assumes no other files are needed by install scripts. A workspace or a project with local dependencies may require additional manifests or source files.

## Run three comparisons

| Input | What to inspect |
|---|---|
| Repeat the same commit | Does the installation layer show CACHED? |
| Change only a label | Can installation be reused while the UI rebuilds? |
| Change a dependency and its lockfile | Does installation run again? |

Use --progress=plain for comparable Buildx logs. Exclude local node_modules and .next via .dockerignore unless the build explicitly consumes them.

## Slow only on a fresh runner?

Compare the previous cache-to reference with the current cache-from reference and inspect import errors. Keep the cache reference separate from the output image. Include mode=max in the comparison if intermediate stages matter. Record import, execution and export times separately. A faster install can be offset by cache transfers.

## References

- [Docker · Optimize cache usage](https://docs.docker.com/build/cache/optimize/)
- [Docker · Registry cache](https://docs.docker.com/build/cache/backends/registry/)
