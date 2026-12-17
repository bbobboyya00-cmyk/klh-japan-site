---
title: "Building Nginx Process Auto-Recovery and Slack Incident Notification Hooks via systemd Unit Extensions"
slug: "systemd-nginx-auto-restart-slack-notification"
date: 2026-12-17T10:54:03+09:00
draft: false
image: ""
description: "An infrastructure configuration note addressing Nginx process termination caused by DNS resolution failures at startup, using systemd auto-restart and Slack notification hooks."
categories: ["Linux System Admin"]
tags: ["systemd", "nginx", "auto-restart", "slack-webhook", "linux-service"]
author: "K-Life Hack"
---

## 1. Architectural Background and Failure Bottlenecks

As infrastructure scale expands, web server or reverse proxy process termination becomes a critical issue that must be avoided. Specifically, if the upstream DNS fails to respond temporarily during Nginx startup or reload, Nginx outputs an `nginx: [emerg] host not found in upstream` error and immediately exits.


If the process does not automatically restart even after network or DNS connectivity is restored, a risk exists that the service outage will persist until manual intervention occurs. Even for issues where root-cause identification takes only a few minutes, the delay in detection often accounts for the majority of the total outage duration. This configuration note covers the setup procedures and operational considerations for automatic process recovery (Auto-Restart) using systemd unit overrides, as well as a lightweight Slack notification system using `ExecStopPost` / `ExecStartPost` hooks.



---

## 2. Nginx DNS Resolution Trap and System Behavior

In a standard configuration, Nginx's operational specification performs DNS resolution for hostnames specified in the `upstream` block only once at startup.



```
[Nginx Startup] ──&gt; [Queries DNS for Upstream Hostnames] ──&gt; [DNS Unresponsive] ──&gt; [Nginx Fatal Crash]
```

If the DNS server is unreachable immediately after startup, Nginx terminates abnormally (Exit Status &gt; 0). Because this issue is caused by temporary network connectivity failures rather than configuration syntax errors, a mechanism to restart the process after network restoration is required. Executing automatic retries at the process control layer prevents service outages caused by transient DNS downtime.



---

## 3. Auto-Restart Configuration via systemd Unit Override

Direct editing of `/lib/systemd/system/nginx.service` managed by a package manager results in changes being overwritten during package updates. Therefore, `systemctl edit nginx` is used to generate a drop-in override file.



```bash
sudo systemctl edit nginx
```

Inject the following override configuration.



```ini
[Service]
Restart=on-failure
RestartSec=1s
ExecStopPost=-/usr/local/bin/nginx-slack.sh down
ExecStartPost=-/usr/local/bin/nginx-slack.sh up

[Unit]
StartLimitIntervalSec=0
```

### Parameter Roles and Constraints

`Restart=on-failure` executes a restart only upon abnormal termination or signal reception, excluding normal exits (exit code 0 or `systemctl stop`). `RestartSec=1s` sets the backoff time from process termination to restart attempt to 1 second. `StartLimitIntervalSec=0` disables systemd's default restart rate limit (StartLimitBurst). This is a required parameter to continuously maintain restart attempts even during prolonged DNS outages.


Commands for applying the settings and verifying reflection are as follows.



```bash
sudo systemctl daemon-reload
sudo systemctl restart nginx
sudo systemctl show nginx -p Restart -p StartLimitIntervalSec
```

---

## 4. Implementation of Event-Driven Slack Notification Script

In addition to simply auto-restarting the process, implement a configuration that notifies engineers upon anomaly detection. Rather than using periodic polling via crontab, systemd service execution hooks (`ExecStopPost`, `ExecStartPost`) are utilized to invoke the notification script in an event-driven manner.


The prefix `-` when invoking the script (e.g., `- /usr/local/bin/nginx-slack.sh`) is an error-ignore flag to ensure that even if the notification script fails, it does not block the management of the Nginx process itself.


The implementation code for `/usr/local/bin/nginx-slack.sh` is as follows.



```bash
#!/bin/bash
# Path: /usr/local/bin/nginx-slack.sh
# Permissions: root:root 700

WEBHOOK="https://hooks.slack.com/services/YOUR/MANAGED/WEBHOOK_URL"
MARK=/run/nginx-alert.down
HOST=$(hostname)

send() {
  curl -s -m 5 -X POST -H 'Content-type: application/json' \
    --data "{\"text\":\"$1\"}" "$WEBHOOK" &gt;/dev/null
}

case "$1" in
  down)
    # Do not notify if stopped by normal administrative action (systemctl stop)
    [ "$SERVICE_RESULT" = "success" ] &amp;&amp; exit 0

    # Spam prevention: Suppress consecutive notifications within 10 minutes (600 seconds)
    if [ -f "$MARK" ] &amp;&amp; [ $(( $(date +%s) - $(stat -c %Y "$MARK") )) -lt 600 ]; then
      exit 0
    fi

    touch "$MARK"
    send "🚨 [$HOST] nginx process aborted unexpectedly (result=$SERVICE_RESULT) - Initiating auto-restart sequence."
    ;;

  up)
    # Do not send recovery notification if not in a failure state (flag file does not exist)
    [ -f "$MARK" ] || exit 0

    rm -f "$MARK"
    send "✅ [$HOST] nginx process recovered and operating normally."
    ;;
esac
```

Grant execution permissions.



```bash
sudo chmod 700 /usr/local/bin/nginx-slack.sh
sudo chown root:root /usr/local/bin/nginx-slack.sh
```

### Script Logic Structure

The `SERVICE_RESULT` environment variable is an internal variable passed by systemd to the hook process. Because it evaluates to `success` during `systemctl stop`, false alerts during manual maintenance are reliably avoided. The flag file (`/run/nginx-alert.down`) is created only during abnormal termination and deleted upon successful restart. This prevents false recovery notifications from being sent during normal OS boots or manual startups. Furthermore, a cooldown mechanism based on a 10-minute timestamp comparison is implemented to prevent Webhook spam if a continuous DNS outage causes a restart loop.



---

## 5. Troubleshooting

Summary of typical configuration friction points and mitigation methods encountered during failures or testing.



### Test Failures Caused by systemctl stop

Executing `systemctl stop nginx` does not satisfy the `Restart=on-failure` condition, so automatic restart and down notifications are not triggered. To verify functionality, kill the master process directly using `kill -9`.



### Process Delays Due to Webhook Unresponsiveness

If `-m 5` (5-second timeout) is omitted from `curl`, the notification process may hang during network failures. Additionally, omitting `ExecStopPost=-` on the systemd side allows the exit code of the notification process to impact systemd's status transitions.



### Monitoring Halt Due to Restart Limits

If setting `StartLimitIntervalSec=0` is omitted, systemd gives up restarting due to default rate limits (e.g., 5 attempts in 10 seconds) and leaves the service permanently halted in a `failed` state.



---

## 6. Terminal Verification Protocols

Example verification logs for status checking and failure simulation after applying settings.



```text
$ sudo systemctl daemon-reload
$ systemctl show nginx -p Restart -p StartLimitIntervalSec

Restart=on-failure
StartLimitIntervalSecUSec=0

$ sudo kill -9 $(cat /run/nginx.pid)
$ sleep 2
$ systemctl status nginx.service

● nginx.service - A high performance web server and a reverse proxy server
     Loaded: loaded (/lib/systemd/system/nginx.service; enabled; vendor preset: enabled)
    Drop-In: /etc/systemd/system/nginx.service.d
             └─override.conf
     Active: active (running) since Thu 2026-12-17 10:15:02 UTC; 1s ago
    Process: 14205 ExecStopPost=/usr/local/bin/nginx-slack.sh down (code=exited, status=0/SUCCESS)
    Process: 14208 ExecStartPost=/usr/local/bin/nginx-slack.sh up (code=exited, status=0/SUCCESS)
   Main PID: 14207 (nginx)
      Tasks: 3 (limit: 4663)
     Memory: 4.2M
        CPU: 12ms
     CGroup: /system.slice/nginx.service
             ├─14207 nginx: master process /usr/sbin/nginx -g daemon on; master_process on;
             ├─14209 nginx: worker process
             └─14210 nginx: worker process
```

---

## 7. Operational Notes

As a routine maintenance procedure, stopping Nginx for maintenance work must always be executed with `systemctl stop nginx`. Using `kill -9` or improper termination commands on the process will unintentionally trigger auto-recovery logic and alert notifications.


When testing notification channel connectivity, verifying the notification script individually can be performed safely by executing it directly with dummy environment variables: `sudo SERVICE_RESULT=exit-code /usr/local/bin/nginx-slack.sh down`


To implement dual monitoring, combining host-internal self-healing via systemd with external monitoring probes (such as GitLab CI Probe or external HTTP monitoring tools) completes a resilient architecture capable of handling hung states where the process is alive but non-responsive.

