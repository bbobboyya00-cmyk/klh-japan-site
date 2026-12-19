---
slug: "opentelemetry-prometheus-distributed-tracing-setup"
date: 2026-08-20T12:43:36+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Why an error trace may be missing from OpenTelemetry"
description: "An error retention rule cannot recover data discarded upstream. Follow 100 fictional requests through two decision points."
tags: ["OpenTelemetry", "sampling"]
lastmod: 2026-12-19T18:15:00+09:00
---

An error retention rule cannot recover data discarded upstream. Follow 100 fictional requests through two decision points.

## Compare candidate sets in Python

This is a set model, not an SDK implementation. The head set is selected early. The tail set can add errors only because it sees all outcomes.

```python
import random
rng = random.Random(12)
traces = list(range(100))
errors = {12, 34, 56, 78}
head = {i for i in traces if rng.random() < .10}
tail = errors | {i for i in head if i not in errors}
print(len(errors & head), len(errors & tail))
print(len((head & errors) | (head - errors)), len(head))
```

```text
0 4
14 14
```

## Interpret the two lines

The first line counts retained failures. With all outcomes available, the right side can select all four.

The second line partitions only the early sample into successes and errors and joins them again. Its size cannot increase.

In a deployment, check SDK decisions, collector arrivals, decision wait time and export failures in order. Correlate a test ID without recording payloads or personal data.

Further reading · [opentelemetry.io](https://opentelemetry.io/docs/concepts/sampling/)

Related guide · [Tracing a model request without storing the prompt](/en/p/opentelemetry-genai-semantic-conventions/)
