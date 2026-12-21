---
slug: "k8s-secret-management-pod-environment"
date: 2026-10-23T10:30:22+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Why a container still sees an old environment variable after a Secret update"
description: "Compare the Secret change time with container startup. First determine whether the application receives a variable or reads a mounted file."
tags: ["Kubernetes", "Access-Control", "Configuration"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/secret/", "/tags/secret/page/1/"]
---

Compare the Secret change time with container startup. First determine whether the application receives a variable or reads a mounted file.

## Inspect references without printing values

These examples assume authorized read access in a test namespace. The second command covers individual env references only. Substitute your own names.

```bash
kubectl -n demo get secret app-config -o name
kubectl -n demo get pod web -o jsonpath='{.spec.containers[*].env[*].valueFrom.secretKeyRef.name}'
```

## If the second command prints nothing

Inspect envFrom and the volume definitions. Empty output alone cannot rule out a Secret dependency.

Environment variables are set at container startup. Test the connection in a new staging container before scheduling a gradual replacement.

Regular volume projections update with a delay and may require application reload. A subPath mount does not receive automatic updates. Compare connection outcomes without logging values.

Further reading · [kubernetes.io](https://kubernetes.io/docs/concepts/configuration/secret/)

Related guide · [Which configuration and data survive pod replacement?](/en/p/k8s-config-persistence-strategy/)
