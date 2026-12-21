---
slug: "k8s-oidc-keycloak-rbac-integration"
date: 2026-11-15T11:52:04+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "Keycloak login works but Kubernetes pod logs are forbidden"
description: "A user can list pods but cannot read logs. Compare the resource and verb before repeating the sign-in flow."
tags: ["Kubernetes", "Access-Control", "Authentication"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/oidc/", "/tags/oidc/page/1/", "/tags/rbac/", "/tags/rbac/page/1/"]
---

A user can list pods but cannot read logs. Compare the resource and verb before repeating the sign-in flow.

## Keep the identity and namespace constant

Run these as the affected user with a kubectl version supporting the subresource flag. Switching to an administrator would change the test.

```bash
kubectl config current-context
kubectl auth can-i get pods -n demo
kubectl auth can-i list pods -n demo
kubectl auth can-i get pods --subresource=log -n demo
```

## Reading yes, yes, no

A final no distinguishes pods from pods/log. Logs can contain sensitive material. Check whether this restriction is intentional.

For three negative decisions, match the namespace and binding subjects to the configured group claims and prefixes. Do not share raw tokens.

If authentication fails before a decision, check the active context and session first. Broadening privileges obscures the original problem.

Further reading · [kubernetes.io](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)

Related guide · [Why a container still sees an old environment variable after a Secret update](/en/p/k8s-secret-management-pod-environment/)
