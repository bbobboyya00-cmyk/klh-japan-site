---
slug: "helm-kubernetes-prometheus-grafana-observability"
date: 2026-07-27T10:09:05+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "An empty Grafana panel after installing monitoring with Helm"
description: "A healthy monitoring release may still miss a service. Trace a single series from the workload to the panel."
tags: ["Helm", "Kubernetes", "Prometheus", "Monitoring"]
lastmod: 2026-12-19T18:15:00+09:00
---

A healthy monitoring release may still miss a service. Trace a single series from the workload to the panel.

## Separate the release and target namespaces

These examples place monitoring in monitoring and the api service in demo. Substitute your actual names.

```bash
helm list -n monitoring
kubectl -n demo get svc api -o wide
kubectl -n demo get endpointslices -l kubernetes.io/service-name=api
kubectl -n demo get pods --show-labels
```

## Find the first missing link

For a selector-based Service with no endpoints, compare pod labels with its selector and check readiness.

If endpoints exist but the target is absent, inspect namespace selection and ServiceMonitor matching where applicable. For a DOWN target read its latest scrape error.

If Prometheus returns data, compare the Grafana data source and expanded variables over the same time window before substituting zeros for missing values.

Further reading · [kubernetes.io](https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/)

Related guide · [Prometheus is firing but the email is missing](/en/p/prometheus-alertmanager-smtp-routing/)
