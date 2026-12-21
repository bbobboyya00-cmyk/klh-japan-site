---
slug: "github-actions-conditional-job-skip"
date: 2026-06-08T14:15:57+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "When a required GitHub Actions check remains pending"
description: "Distinguish a filtered workflow from a skipped job within a run. Vary one changed path at a time and check whether the required check name is actually reported."
tags: ["GitHub-Actions", "CI"]
lastmod: 2026-12-21T15:00:00+09:00
---

Record the exact required check name and commit before retrying a pending pull request. In Actions, look for a run that corresponds to that revision. A workflow that never started and a job waiting for a runner have different owners.

## Compare like with like

| Observation | Inspect | Control |
| --- | --- | --- |
| No run on a docs-only PR | Paths, ignored paths and base branch | A source-only PR against the same base |
| A skipped job inside a run | Job conditions and dependencies | Confirm that tests actually ran |
| Successful run but pending requirement | Expected name, provider and SHA | Check for a rule referring to the former job name |
| Pending only after queue entry | Subscription to `merge_group` | Compare the PR run with the merge group run |

Filtering out an entire workflow can leave a required result unreported. A skipped job inside a workflow can count as successful, so its status alone cannot demonstrate that tests ran.

## Keep the required test independent of path filters

This example assumes a Python project targeting main, a merge queue and standard-library tests in `tests/test_*.py`. Omit the merge group trigger for a repository without a queue.

```yaml
name: Python checks
on:
  pull_request:
    branches: [main]
  merge_group:
    types: [checks_requested]
permissions:
  contents: read
jobs:
  unit:
    name: python-unit
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python3 -m unittest discover -s tests -v
```

Use a test repository to compare a docs-only change with a deliberately failing test. Check the number of executed tests because unittest can succeed with zero discovered tests.

Keep the required job’s name and purpose stable. Do not let a PR title waive a mandatory test or interpolate it into a shell command. Put expensive optional work in a different job.

## References and next steps

- [GitHub · Required checks](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks)
- [GitHub · Script injections](https://docs.github.com/en/actions/concepts/security/script-injections)
- [A GitHub Actions test disappeared after a merge](/en/p/github-actions-ci-pipeline-diagnostics-merge-resolution/)
- [Check a replacement self-hosted runner before moving builds](/en/p/github-actions-self-hosted-runner-migration/)
