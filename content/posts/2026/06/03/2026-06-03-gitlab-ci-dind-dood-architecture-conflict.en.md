---
slug: "gitlab-ci-dind-dood-architecture-conflict"
date: 2026-06-03T23:55:47+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Conflicting Docker endpoints in a GitLab runner"
description: "Identify the intended daemon before changing the runner. Access to a host socket conveys substantial privileges. Compare designs in isolation and keep untrusted jobs off the host daemon."
tags: ["Docker", "GitLab-CI", "CI"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/docker-in-docker/", "/tags/docker-in-docker/page/1/", "/tags/dood/", "/tags/dood/page/1/"]
---

A GitLab Docker executor can start a job successfully even when the Docker client inside the job cannot reach its own daemon. Record which connection creates the job and which one receives its build requests.

## Match observations to configuration

Use an isolated test runner. Verify that the configured endpoint is trusted first. These read-only checks run inside the job and avoid dumping environment values and certificates. Redact context names before sharing output.

```bash
for key in DOCKER_HOST DOCKER_CONTEXT DOCKER_TLS_VERIFY DOCKER_CERT_PATH; do
  if printenv "$key" >/dev/null; then echo "$key is set"; fi
done
if test -S /var/run/docker.sock; then echo "local socket exists"; fi
docker context show
docker version --format '{{.Client.Version}} -> {{.Server.Version}}'
```

| Observation | Next check |
| --- | --- |
| No CLI | Whether the job image contains the client |
| Socket exists but a different host fails | Explicit command options, `DOCKER_CONTEXT` and `DOCKER_HOST` |
| Service name cannot resolve | DinD service and network alias |
| Certificate error | TLS mode and certificate sharing between client and service |

## A successful connection can still reach the wrong daemon

Sharing the host socket can affect other jobs on the same daemon. A read-only socket mount does not restrict the operations accepted by the API. Docker-in-Docker uses a separate daemon in a service with its own startup and certificate requirements.

Avoid mixing both techniques or broadening privileges to make the error disappear. On an isolated copy, remove one conflicting setting at a time. Verify the target against the runner owner’s design before resuming builds.

## References and next steps

- [GitLab · Docker builds](https://docs.gitlab.com/ci/docker/using_docker_build/)
- [Docker · CLI environment](https://docs.docker.com/reference/cli/docker/)
- [Where an offline GitLab pipeline stops pulling from Harbor](/en/p/airgap-gitlab-ci-harbor-pipeline/)
- [Testing the lifetime of a BuildKit secret with dummy data](/en/p/docker-buildx-bake-secrets-management/)
