---
slug: "kubebuilder-crd-controller-implementation"
date: 2026-11-11T11:00:35+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Why a Kubebuilder reconciler keeps writing"
description: "If writes continue after the desired replica count is reached, isolate the decision outside the cluster."
tags: ["Python", "Kubernetes", "Configuration"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/kubebuilder/", "/tags/kubebuilder/page/1/"]
---

If writes continue after the desired replica count is reached, isolate the decision outside the cluster.

## Model one owned field

In this Python model None means the child is absent. A failed API request must not be treated as absence.

```python
def plan(desired, actual):
    if actual is None:
        return "create"
    return "update" if desired != actual else "skip"

for replicas in (None, 1, 3, 3):
    print(replicas, plan(3, replicas))
```

```text
None create
1 update
3 skip
3 skip
```

## Inspect the last two calls

Both return skip. If a controller writes every time, check whether its comparison includes timestamps or server-assigned metadata.

Map only the fields owned by this controller from parent spec to child spec. Observe readiness separately through status.

Handle access failures, conflicts and ongoing deletion separately. Replay an event and count whether the second pass creates another write.

Further reading · [book.kubebuilder.io](https://book.kubebuilder.io/cronjob-tutorial/controller-implementation)

Related guide · [Same StatefulSet pod name, different data](/en/p/k8s-statefulset-architecture-storage/)
