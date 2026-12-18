---
title: "Review a Git rebase with a second worktree and range-diff"
slug: "advanced-git-worktree-cherrypick-signing"
date: 2026-12-07T10:59:22+09:00
draft: false
lastmod: 2026-12-19T06:00:00+09:00
image: ""
description: "Preserve a branch tip, inspect two versions side by side and check commit signatures after rewriting history."
categories: ["DevOps Logistics"]
tags: ["git-worktree", "git-rebase", "git-cherry-pick", "zdiff3", "oct-git"]
author: "K-Life Hack"
---

After a rebase, two branches can have identical final files and still contain different patches. The review below keeps a reference to the old tip so you can compare the patch series and test both versions.

### 1. Modern Git Global Configuration and Dynamic Identity

Because default Git configurations prioritize backward compatibility, optimizing them for modern team development is necessary.



```ini
[init]
    defaultBranch = main
[pull]
    ff = only
[push]
    autoSetupRemote = true
[fetch]
    prune = true
[merge]
    conflictStyle = zdiff3
[diff]
    algorithm = histogram
[rerere]
    enabled = true
[rebase]
    autoSquash = true
    updateRefs = true
[branch]
    sort = -committerdate
```

Additionally, to prevent misusing organizational and personal accounts, configure conditional includes based on directories.



```ini
# ~/.gitconfig
[includeIf "gitdir:~/work/"]
    path = ~/.gitconfig-work

```

```ini

ini
# ~/.gitconfig-work
[user]
name = Engineer Name
email = engineer@enterprise-domain.com

```

### Compare a rewritten branch without losing the original

Start from a clean working tree. Create a local tag with an unused name before rewriting commits. A tag keeps the original tip available even when rebase is configured to update branch references.

```sh
git status --short
git tag review-before
git worktree list
```

After the rewrite, use the actual old and new base commits in the following comparison.

```sh
git range-diff "$OLD_BASE"..review-before "$NEW_BASE"..HEAD
git diff --stat review-before HEAD
git log --show-signature -3
```

Range-diff compares the patch series. A tree diff alone can hide the fact that two changes were combined. Rewriting also creates new commit IDs, so inspect signatures again.

### Inspect the old tree independently

```sh
git worktree add --detach ../review-old review-before
```

Use an unused directory. Run the same tests in both trees and record any differences. Check for untracked output before removing the temporary worktree. If the remote moved during review, fetch and examine the new commits before publishing.

[Git worktree](https://git-scm.com/docs/git-worktree) · [Git range-diff](https://git-scm.com/docs/git-range-diff)
