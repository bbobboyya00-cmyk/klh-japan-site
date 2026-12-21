---
slug: "docker-buildx-bake-ssh-forwarding"
date: 2026-08-07T10:05:58+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "When Buildx Bake cannot see the SSH agent"
description: "A working local Git client does not establish agent forwarding. Match the loaded identity, Bake target and RUN mount. Keep private keys out of the image and verify host keys independently."
tags: ["Docker", "BuildKit", "SSH"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/ssh-key-permission-denied/", "/tags/ssh-key-permission-denied/page/1/"]
---

A successful Git command on the host tells you little about an SSH mount in a Bake target. Test the socket before introducing a repository, DNS and host key verification into the same failure.

## Match the target and mount IDs

Use a trusted local builder and a dedicated test agent. In an empty directory save these as `docker-bake.hcl` and `Dockerfile` respectively. The builder needs access to the base image and Dockerfile frontend.

```hcl
target "probe" {
  context = "."
  dockerfile = "Dockerfile"
  ssh = [{ id = "default" }]
}
```

```dockerfile
# syntax=docker/dockerfile:1
FROM alpine:3.21
RUN --mount=type=ssh,id=default,required=true test -S "$SSH_AUTH_SOCK"
RUN test -z "${SSH_AUTH_SOCK:-}"
```

## Find the last boundary that worked

Run the following from the same shell. The print step resolves the build definition only. Keep its output private when inspecting a project that contains sensitive build settings.

```bash
test -S "${SSH_AUTH_SOCK:-}" && echo socket
ssh-add -l >/dev/null && echo identities
docker buildx bake --print probe
```

1. No `socket` means the client environment or socket needs attention. No `identities` means the agent may be unavailable or have no test key loaded.
2. Look for `ssh` and `default` on the resolved probe target. Run `docker buildx bake --no-cache probe` to avoid trusting a cached success.
3. The first step tests for a socket. The second checks that the variable did not carry over. Remove only the `ssh` line from the HCL file and repeat. The required mount should now fail in the first step.

A pass cannot verify repository access or the identity of a remote server. For the real checkout, use host keys verified through a trusted channel. A build with the socket can request signatures, so keep untrusted Dockerfiles away from your agent.

## References and next steps

- [Docker · Bake target.ssh](https://docs.docker.com/build/bake/reference/#targetssh)
- [Dockerfile · SSH mounts](https://docs.docker.com/reference/dockerfile/#run---mounttypessh)
- [Testing the lifetime of a BuildKit secret with dummy data](/en/p/docker-buildx-bake-secrets-management/)
- [Next.js CI: why BuildKit reruns npm ci after a text edit](/en/p/nextjs-buildkit-registry-cache-optimization/)
