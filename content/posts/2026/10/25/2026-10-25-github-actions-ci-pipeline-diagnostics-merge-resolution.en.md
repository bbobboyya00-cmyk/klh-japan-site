---
slug: "github-actions-ci-pipeline-diagnostics-merge-resolution"
date: 2026-10-25T10:35:56+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "A GitHub Actions test disappeared after a merge"
description: "Distinguish a failing test from an absent workflow run. For a missing run, inspect the workflow location on the merged branch and its event filters first."
tags: ["Git", "GitHub-Actions", "CI"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/gradle/", "/tags/gradle/page/1/", "/tags/ci-cd/", "/tags/ci-cd/page/1/"]
---

The pull request passed its tests but main shows no run after the merge. Running Gradle locally cannot tell you whether GitHub found a workflow at the merged revision.

## Inspect the committed tree

These read-only commands assume the merged commit is available locally as HEAD. Stop if the first SHA differs from the revision on GitHub. The final command also requires the first parent in local history.

```bash
git rev-parse --verify HEAD
git ls-tree -r --name-only HEAD -- .github/workflows/
git log -5 --oneline -- .github/workflows/
git diff --name-status -M HEAD^1 HEAD -- .github/workflows/ docs/
```

An illustrative result is `R100 .github/workflows/ci.yml docs/ci.yml`. The file moved without a content change. GitHub looks for workflow YAML directly under `.github/workflows/`. An uncommitted local repair will not show up in `git ls-tree`.

## If the file exists, compare the events

Read `git show HEAD:.github/workflows/ci.yml`, substituting the name from the listing. Check event eligibility before investigating the build tool.

| Configuration | PR update targeting main | Push to main after merge |
| --- | --- | --- |
| Only `pull_request` | Eligible | Excluded |
| Only `push` on `branches: [main]` | PR event excluded | Eligible |
| Both | Eligible | Eligible |

This assumes no additional filters. Also inspect path rules, permissions, Actions settings and skip instructions in commit messages.

## Verify the repair

Restore the definition in a reviewed branch and include only the intended events. After merging, check for a push run at the target SHA and inspect the test count. A pending required check on the PR itself calls for a different investigation.

## References and next steps

- [GitHub · Workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)
- [Git · ls-tree](https://git-scm.com/docs/git-ls-tree)
- [When a required GitHub Actions check remains pending](/en/p/github-actions-conditional-job-skip/)
- [SSH deployment succeeded in Actions but the old version is still live](/en/p/github-actions-ssh-cd-automation/)
