---
slug: "github-actions-k8s-self-hosted-runner"
date: 2026-06-04T18:02:35+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "When only the GitHub Actions runner cannot reach Kubernetes"
description: "A laptop and a runner can resolve different endpoints or identities. Separate a queued job from a kubectl failure inside a running job."
tags: ["GitHub-Actions", "Kubernetes"]
aliases: ["/p/github-actions-self-hosted-k8s-cicd/", "/p/github-actions-windows-runner-kubernetes/", "/p/github-actions-windows-runner-kubernetes/", "/p/github-actions-windows-runner-kubernetes/", "/p/github-actions-windows-runner-kubernetes/", "/p/github-actions-windows-runner-kubernetes/"]
lastmod: 2026-12-19T18:15:00+09:00
---

A laptop and a runner can resolve different endpoints or identities. Separate a queued job from a kubectl failure inside a running job.

## Identify the execution environment

For a queued job, check runs-on labels, runner group access and online status. Inside a trusted running job, replace staging with the intended namespace and run these checks.

```bash
kubectl config current-context
kubectl auth can-i get deployments -n staging
kubectl -n staging get deployments
```

## Start at the last successful step

Reading the context is a local operation. If the next step fails on DNS or times out, check name resolution and reachability from the runner.

A no answer calls for an identity, namespace and verb check. Listing deployments requires list. If get returns yes and enumeration fails, repeat the authorization check with list.

For a certificate parsing error, verify line breaks and double encoding at the provisioning step. Base64 is reversible. Keep certificate verification enabled and never print the full configuration or decoded credentials.

Further reading · [docs.github.com](https://docs.github.com/en/actions/concepts/runners/self-hosted-runners)

Related guide · [Keycloak login works but Kubernetes pod logs are forbidden](/en/p/k8s-oidc-keycloak-rbac-integration/)
