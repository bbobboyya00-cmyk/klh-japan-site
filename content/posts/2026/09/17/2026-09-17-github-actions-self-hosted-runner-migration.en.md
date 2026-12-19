---
slug: "github-actions-self-hosted-runner-migration"
date: 2026-09-17T10:13:20+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Check a replacement self-hosted runner before moving builds"
description: "Before retiring a runner, isolate its replacement with a manual job. Separate scheduling failures from build failures."
tags: ["GitHub-Actions", "runner"]
aliases: ["/p/aws-lightsail-github-actions-selfhosted-runner-cd/", "/p/aws-lightsail-github-actions-selfhosted-runner-cd/"]
lastmod: 2026-12-19T18:15:00+09:00
---

Before retiring a runner, isolate its replacement with a manual job. Separate scheduling failures from build failures.

## Use a pilot label

Use a trusted private test repository. Assign pilot only to the replacement Linux runner. No checkout or production secrets are needed.

```yaml
name: Runner identity
on: workflow_dispatch
permissions: {}
jobs:
  probe:
    runs-on: [self-hosted, linux, pilot]
    steps:
      - run: |
          uname -s
          uname -m
          git --version
```

## Queued versus failed

If queued, check all labels on one runner, repository eligibility for the group and online status.

If Git is missing, compare service-account command resolution with the interactive shell. Avoid printing the entire environment.

A passing probe says nothing about output parity. Build the same commit on both runners and compare tests before moving jobs in batches.

Further reading · [docs.github.com](https://docs.github.com/en/actions/concepts/runners/self-hosted-runners)

Related guide · [When only the GitHub Actions runner cannot reach Kubernetes](/en/p/github-actions-k8s-self-hosted-runner/)
