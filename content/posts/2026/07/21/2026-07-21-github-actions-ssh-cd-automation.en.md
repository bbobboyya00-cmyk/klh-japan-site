---
slug: "github-actions-ssh-cd-automation"
date: 2026-07-21T10:17:23+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "SSH deployment succeeded in Actions but the old version is still live"
description: "A zero SSH exit status cannot identify the version reaching users. Compare the workflow, checkout and running application."
tags: ["Git", "GitHub-Actions", "SSH", "CI"]
lastmod: 2026-12-21T15:00:00+09:00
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

## Compare three identifiers

The letters below stand for revisions. Use full commit IDs in practice and resolve build numbers through release records.

| Job target | Remote HEAD | Serving version | Next check |
| --- | --- | --- | --- |
| A | B | B | Did the branch advance after the job began? |
| A | A | B | Process start time and working directory |
| A | A | Both A and B | Rollout progress across all serving targets |

For a static Hugo site, compare generated files in place of a process. Compare the set of post URLs in the published search index with the same revision built locally. Matching URLs alone cannot detect a stale article body, so verify a changed heading as well.

Further reading · [docs.github.com](https://docs.github.com/en/actions/concepts/workflows-and-actions/deployment-environments)

Related guide · [Check a replacement self-hosted runner before moving builds](/en/p/github-actions-self-hosted-runner-migration/)

[How we matched 157 Japanese Hugo posts against 155 English posts](/en/p/hugo-bilingual-permalink-audit/)
