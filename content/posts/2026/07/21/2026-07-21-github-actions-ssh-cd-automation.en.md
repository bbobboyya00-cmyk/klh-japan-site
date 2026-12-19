---
slug: "github-actions-ssh-cd-automation"
date: 2026-07-21T10:17:23+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "SSH deployment succeeded in Actions but the old version is still live"
description: "A zero SSH exit status cannot identify the version reaching users. Compare the workflow, checkout and running application."
tags: ["GitHub-Actions", "SSH"]
lastmod: 2026-12-19T18:15:00+09:00
---

A zero SSH exit status cannot identify the version reaching users. Compare the workflow, checkout and running application.

## Read the deployment checkout

For a Git-based deployment, run these read-only checks inside the authorized staging checkout.

```bash
git rev-parse HEAD
git status --short
git log -1 --format='%h %s'
```

## Trace the revision boundary

Compare HEAD with the full SHA used by the build. Fetching the branch tip again during deployment can select another commit.

A matching revision can still have local modifications. Identify their owner before touching the working tree.

If the checkout is clean, compare the running build identifier across targets. Before redeployment, verify approval requirements and a known-good artifact. Keep SSH keys out of logs.

Further reading · [docs.github.com](https://docs.github.com/en/actions/concepts/workflows-and-actions/deployment-environments)

Related guide · [Check a replacement self-hosted runner before moving builds](/en/p/github-actions-self-hosted-runner-migration/)
