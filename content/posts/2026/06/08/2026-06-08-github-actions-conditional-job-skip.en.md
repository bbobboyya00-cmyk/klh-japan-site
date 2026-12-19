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
lastmod: 2026-12-19T18:15:00+09:00
---

Distinguish a filtered workflow from a skipped job within a run. Vary one changed path at a time and check whether the required check name is actually reported.

## 1. Issues Caused by Skipping the Entire Workflow

As an approach to lower CI execution costs, path filtering (`paths-ignore`) or suppressing the entire workflow trigger via commit messages is often considered first.

### Configuration Example Using Path Filtering

```yaml
on:
  pull_request:
    branches:
      - main
    paths-ignore:
      - '**.md'
      - 'docs/**'
```

### Resulting Issue

If "Required Status Checks" are enabled in GitHub's branch protection rules, configuring the workflow itself not to trigger prevents GitHub from detecting the initialization of the corresponding status check. As a result, the status check remains in a "<b>Pending</b>" state indefinitely on the PR screen, locking the merge button.

### Solution

To avoid this issue, the <b>workflow itself must always be triggered</b> so that GitHub recognizes the status check. Then, you can dynamically skip heavy test jobs using conditional branching (`if`) inside the workflow. In GitHub Actions, even if a job ends with a "`skipped`" status, it still satisfies the "Success" condition of the required status check, allowing you to safely proceed with the merge.

## 2. Implementation Patterns for Conditional Job Skipping

### Pattern 1: Simple Evaluation by PR Title

The simplest implementation is to determine whether the PR title contains a specific keyword (e.g., `ci skip`).

```yaml
jobs:
  test:
    runs-on: ubuntu-latest
    if: ${{ !contains(github.event.pull_request.title, '[ci skip]') }}
    steps:
      - uses: actions/checkout@v4
      - name: Run Tests
        run: npm test
```

The `contains` function in GitHub Actions is case-insensitive. Therefore, it works without additional normalization processing even for variations such as `[ci skip]`, `[CI SKIP]`, or `Ci Skip`.

---

### Pattern 2: Separating Evaluation Logic and Execution Jobs

While Pattern 1 is concise, it has the drawback that when the entire job is skipped, it is difficult to leave logs explaining "why it was skipped." To resolve this, we separate the evaluation job and the execution job.

```yaml
jobs:
  check-skip:
    runs-on: ubuntu-latest
    outputs:
      should-skip: ${{ steps.skip-eval.outputs.should-skip }}
    steps:
      - id: skip-eval
        run: |
          if [[ "${{ github.event.pull_request.title }}" =~ "\[ci skip\]" ]]; then
            echo "should-skip=true" >> $GITHUB_OUTPUT
          else
            echo "should-skip=false" >> $GITHUB_OUTPUT
          fi

  test:
    needs: check-skip
    if: ${{ needs.check-skip.outputs.should-skip != 'true' }}
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run Tests
        run: npm test
```

---

### Pattern 3: Robust Configuration with a Dedicated Status Check Job (ci-result)

In production operations, rewriting GitHub's branch protection rules (the target name of the required status check) every time you rename or split test jobs incurs high operational overhead and invites configuration errors.

To prevent this, we recommend a configuration that defines a lightweight static job `ci-result` that only performs the final pass/fail evaluation, and registering only this `ci-result` in the branch protection rules.

```yaml
jobs:
  pr-test:
    runs-on: ubuntu-latest
    if: ${{ !contains(github.event.pull_request.title, '[ci skip]') }}
    steps:
      - uses: actions/checkout@v4
      - name: Run Tests
        run: npm test

  ci-result:
    runs-on: ubuntu-latest
    needs: pr-test
    if: always()
    steps:
      - name: Check test result
        run: |
          RESULT="${{ needs.pr-test.result }}"
          if [ "$RESULT" = "success" ] || [ "$RESULT" = "skipped" ]; then
            echo "CI passed or skipped successfully."
            exit 0
          else
            echo "CI failed."
            exit 1
          fi
```

#### Benefits of This Configuration

1. <b>Immutable Status Check Name</b>: Since the branch protection rule only needs to monitor `ci-result`, there is no need to change the protection rule even if you split or rename internal test jobs (`pr-test`).

2. <b>Deterministic Error Handling</b>: If a test fails, it is reliably blocked with `exit 1`, and if skipped, it safely allows merging with `exit 0`.

## 3. Selection Criteria for Skip Triggers

When introducing conditional skipping, which trigger to adopt depends on the organization's operational policy.

| Skip Strategy | Implementation Mechanism | Pros | Cons |
| :--- | :--- | :--- | :--- |
| <b>Path-based (`paths-ignore`)</b> | Skip when specific extensions or directories are modified | - Fully automated<br/>- No manual operation required by developers | - Conflicts with required status checks occur<br/>- Cannot handle modifications of only comments in code |
| <b>PR Title-based</b> | Include phrases like `[ci skip]` in the PR title | - Skip intent is clearly visible from the PR list<br/>- Easy to configure | - Risk of skipping due to developer misoperation |
| <b>Label-based</b> | Add a `ci-skip` label to the PR | - Permission management is possible (e.g., allowing only reviewers to add labels) | - Incurs the effort of adding labels |

## 4. Operational Governance and Impact on Production CD

While CI skipping is a powerful feature, its abuse increases the risk of unverified code mixing into the main branch. We recommend establishing the following guidelines.

* <b>Definition of Targets Prohibited from Skipping</b>: For PRs that modify the following files, CI skipping is prohibited regardless of the title.
  * Authentication and authorization logic
  * Database migration scripts (DDL/DML)
  * Infrastructure definition files (Terraform, CloudFormation, etc.)
  * Dockerfile and container orchestration configurations
  * CI/CD definitions themselves under `.github/workflows/`
* <b>Separation from Production CD Pipelines</b>: Even if CI skipping is allowed during the PR phase, design the deployment (CD) pipeline after merging into the main branch to <b>never allow skipping</b>. By always running full tests and builds during post-merge artifact creation and deployment to staging environments, you ensure final safety.

## Further reading

- [docs.github.com · control jobs with conditions](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-jobs-with-conditions)
- [A GitHub Actions test disappeared after a merge](/en/p/github-actions-ci-pipeline-diagnostics-merge-resolution/)
