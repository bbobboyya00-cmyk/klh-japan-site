---
slug: "prometheus-alertmanager-smtp-routing"
date: 2026-06-07T14:07:57+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Prometheus is firing but the email is missing"
description: "Follow one label set from firing time through Alertmanager receipt, grouping delay and mail delivery. Trace the first notification before adjusting repeat intervals."
tags: ["Prometheus", "Monitoring"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/alertmanager/", "/tags/alertmanager/page/1/", "/tags/smtp-configuration/", "/tags/smtp-configuration/page/1/"]
---

Follow one label set from firing time through Alertmanager receipt, grouping delay and mail delivery. Trace the first notification before adjusting repeat intervals.

## 1. Decoupled Architecture of Evaluation and Routing

In the monitoring pipeline, Prometheus and Alertmanager divide responsibilities as follows. This separation is based on the Single Responsibility Principle.

| Component | Role | Specific Processing | Output |
| :--- | :--- | :--- | :--- |
| <b>Prometheus</b> | <b>Evaluation Engine</b> | Evaluates rules defined in `rule_files` at each evaluation interval (e.g., 30 seconds). | Generates alerts in the "firing" state when conditions are met and sends them to Alertmanager via HTTP POST. |
| <b>Alertmanager</b> | <b>Routing Engine</b> | Applies grouping, inhibition, and silence processing to received alerts. | Delivers organized notifications to external notification channels (Email, Slack, etc.). |

<b>Why Separation is Necessary</b>

1. <b>Engine Specialization</b>: Prometheus specializes in read/write performance as a time-series database (TSDB). By eliminating external network protocols, retry logic, rate limiting, and state management (such as SMTP or Webhook integration), the stability of the core engine is guaranteed.

2. <b>Ensuring High Availability</b>: It becomes possible to aggregate and send alerts from multiple Prometheus servers to a redundant Alertmanager cluster, eliminating single points of failure (SPOF) in the notification path.

---

## 2. Alert Rule Components and State Transitions

Alert rules in Prometheus are defined in YAML format. Example of a rule definition to detect GPU temperature rise:

```yaml
- alert: GpuHighTemperature
  expr: gpu_temperature_celsius > 80
  for: 5m
  labels:
    severity: warning
    component: gpu
  annotations:
    summary: "GPU temp on {{ $labels.host }}/{{ $labels.gpu }} = {{ $value }}°C"
    description: |
      GPU {{ $labels.gpu }} on {{ $labels.host }} has been > 80°C for 5 minutes.
      Threshold: 80°C / Critical: 85°C.
      Check: nvidia-smi -q -d TEMPERATURE
```

The functions of the core parameters are as follows:

* <b>`expr`</b>: The PromQL expression that serves as the evaluation condition. If this expression returns a result (time-series data), the alert condition is considered met.
* <b>`for`</b>: The waiting time from when the condition is met until the alert actually transitions to the "firing" state. This prevents false positives caused by temporary spikes.
* <b>`labels`</b>: Metadata attached to the alert. Used as criteria for routing and grouping in Alertmanager.
* <b>`annotations`</b>: Templates used for notification text. Dynamic information can be embedded using variables such as `{{ $labels.host }}` and `{{ $value }}`.

Due to the presence of the `for` parameter, the alert state transition lifecycle transitions through the following three states:

```
                  [ When expr returned data ]
  +------------+  -------------------->  +------------+
  |  inactive  |                            |  pending   |
  +------------+  <--------------------  +------------+
        ^         [ When the expr result is empty ]   |
        |                                      | [ Time specified in 'for' elapses ]
        |                                      v
        |                                +------------+
        +--------------------------------|   firing   |
       [ When the expr result is empty ] +------------+
                (Sending RESOLVED Notifications)
```

* <b>`inactive`</b>: Normal state. The PromQL evaluation result is empty.
* <b>`pending`</b>: Anomaly detected, but the period specified by `for` has not elapsed yet (under validation). Notifications are not sent at this stage.
* <b>`firing`</b>: The anomalous state has persisted, and the notification is confirmed. Alerts are forwarded to Alertmanager. Once the condition is resolved, a `RESOLVED` notification is automatically sent.

---

## 3. Three Control Features to Suppress Alert Storms

When a large-scale failure occurs, an "alert storm" where a massive volume of notifications is sent simultaneously increases the cognitive load on operators and leads to critical failures being overlooked. Alertmanager provides three control features to prevent this.

### ① Grouping (`group_by`)

Aggregates similar alerts into a single notification. For example, if multiple components on the same host trigger warnings simultaneously, they are grouped and notified per host rather than individually.

```yaml
route:
  group_by: ['alertname', 'severity']
  group_wait: 30s        # Time to Buffer After First Alert Received
  group_interval: 5m     # Interval between notification of new alerts in the same group
```

### ② Inhibition (`inhibit_rules`)

Suppresses notifications for related "dependent alerts" when a specific "trigger alert" has already occurred. For example, if the host itself is down (`HostDown`), monitoring alerts for individual processes or GPUs on that host are unnecessary, so their notifications are muted.

```yaml
inhibit_rules:
  - source_matchers: [alertname="HostDown"]
    target_matchers: [severity=~"warning|info"]
    equal: ['host']
```

The inhibition rule is applied only when the labels specified in `equal` (in this case, `host`) match.

### ③ Resend Control (`repeat_interval`)

Controls the interval for repeating the same notification for unresolved alerts. This reduces the risk of alerts being left unaddressed while preventing frequent resending.

```yaml
route:
  repeat_interval: 4h    # Resend interval for unresolved alerts
```


## 4. Trace the handoff to mail delivery

Suppose a new group starts firing at 10:00:00 with group_wait set to 30 seconds. At 10:00:10 the initial wait has not elapsed. A short alert that resolves inside this window may produce no notification.

After that window, identify the matched receiver, silences and inhibition rules. If notification was attempted, correlate the timestamp with the SMTP response and acceptance record.

Match the TLS mode and port to the provider documentation. Keep encryption enabled and send one controlled test to a dedicated mailbox.


## Further reading

- [prometheus.io](https://prometheus.io/docs/alerting/latest/configuration/)
- [Logwatch mail is missing: separate generation from delivery](/en/p/logwatch-postfix-log-monitoring-setup/)
