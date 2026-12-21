---
slug: "opentelemetry-genai-semantic-conventions"
date: 2026-11-29T10:45:48+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "Tracing a model request without storing the prompt"
description: "For a retried call, compare parent duration with each attempt. Use synthetic input to check whether instrumentation captures prompts, responses or authorization headers before enabling it on real requests."
tags: ["Python", "OpenTelemetry", "Monitoring", "Logging"]
lastmod: 2026-12-19T18:15:00+09:00
---

For a retried call, compare parent duration with each attempt. Use synthetic input to check whether instrumentation captures prompts, responses or authorization headers before enabling it on real requests.

> Logs and figures below illustrate how to interpret the output. Values vary by environment.

## Architecture Overview and Telemetry Integration

OpenTelemetry is a framework that collects, processes, and exports traces, metrics, and logs by binding each signal to a unified context (Trace ID, Span ID, Resource Attributes). It does not provide storage or visualization layers itself; instead, it transmits data via OTLP (OpenTelemetry Protocol) to diverse backends such as Prometheus, Grafana Tempo, Jaeger, and Datadog.

```text
+--------------------------------------------------------------------------------------------------+
|                                    OpenTelemetry (OTel) Scope                                    |
|                                                                                                  |
|  [Applications & AI Pipelines]                                                                   |
|          │                                                                                       |
|          ▼                                                                                       |
|   Instrumentation ──────► Collection ──────► Processing / Transformation ──────► Export Pipeline |
|  (Tracing, Metrics, Logs)  (gRPC / HTTP OTLP)  (Batching, Filtering, Sampling)   (Vendor-Neutral) |
|                                                                                         │        |
|                                                                                         ▼        |
|                                                       [Storage & Visualization Backends]         |
|                                                       Prometheus, Jaeger, Grafana Tempo,         |
|                                                       Datadog, Arize Phoenix, Langfuse           |
+--------------------------------------------------------------------------------------------------+
```

Context propagation utilizes the W3C TraceContext specification (`traceparent` header). This generates a directed acyclic graph (DAG) structured span tree spanning across distributed microservices and LLM orchestrators.

`traceparent = version-traceid-parentid-traceflags`

## Select fields before export

This local Python example uses no external model. Keep only approved timing fields from a dictionary that also contains a sample prompt.

```python
sample = {"operation": "chat", "ms": 420, "attempt": 2, "prompt": "demo"}
allowed = ("operation", "ms", "attempt")
event = {k: sample[k] for k in allowed}
assert "prompt" not in event
print(event)
```

Only chat, 420 and 2 remain as values. Instrumentation can collect data independently. Send a unique synthetic marker through staging and check attributes, events, exceptions and exported logs for accidental capture.

## Separate retry time from call time

For sequential attempts of 300 ms and 420 ms within a 1,000 ms parent, investigate the remaining 280 ms for backoff and preparation. This subtraction does not work for overlapping calls.

Pin attribute names to the semantic convention version used by the integration. The ms field here is local, not a standard attribute.

## Further reading

- [opentelemetry.io](https://opentelemetry.io/docs/specs/semconv/gen-ai/)
- [Why an error trace may be missing from OpenTelemetry](/en/p/opentelemetry-prometheus-distributed-tracing-setup/)
