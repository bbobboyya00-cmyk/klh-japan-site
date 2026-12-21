---
slug: "uptime-kuma-container-deployment-validation"
date: 2026-12-15T10:09:17+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Uptime Kuma can reach other sites but misses yours"
description: "Compare name resolution from the monitor with your browser. In particular, localhost points at the monitor itself. Test history persistence separately after recreation."
tags: ["Docker", "Monitoring"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/uptime-kuma/", "/tags/uptime-kuma/page/1/", "/tags/synthetic-monitoring/", "/tags/synthetic-monitoring/page/1/"]
---

Compare name resolution from the monitor with your browser. In particular, localhost points at the monitor itself. Test history persistence separately after recreation.

> Logs and figures below illustrate how to interpret the output. Values vary by environment.

## Container Deployment Pipeline

Uptime Kuma adopts a single-binary/container architecture based on Node.js and SQLite, enabling environmental isolation with minimal dependencies on the host OS. The deployment procedure using the Docker CLI is shown below.

### 1. Image Acquisition

Pull the major version 2 container image of Uptime Kuma from the official registry to the local daemon.

```bash
docker pull louislam/uptime-kuma:2
```

### 2. Container Startup

Start the container by specifying the following run options:

```bash
docker run -d \
  --restart=always \
  -p 127.0.0.1:3001:3001 \
  -v uptime-kuma:/app/data \
  --name uptime-kuma \
  louislam/uptime-kuma:2
```

#### Parameter Specifications

* `-d`: Runs the process as a background daemon, detaching control from the invoking shell.
* `--restart=always`: Automatically restarts the container via the Docker daemon upon host reboot or an unexpected internal process crash.
* `-p 127.0.0.1:3001:3001`: Binds port 3001 on the host to port 3001 of the container (used for the Node.js web server and WebSocket communication).
* `-v uptime-kuma:/app/data`: Mounts the named volume `uptime-kuma` to `/app/data` inside the container. This persists the internal SQLite database (`kuma.db`) and configuration files, preventing data loss during container upgrades.
* `--name uptime-kuma`: Assigns a unique identifier within the Docker namespace, facilitating lifecycle management.

## Initial Bootstrap and Endpoint Registration

After the container completes its startup, perform the initial administrative configuration via an HTTP client.

1. <b>Accessing the Administrative Interface</b>
Access the following URL via a web browser:

    ```text
    http://localhost:3001
    ```

*Note: In remote environments, replace this with the appropriate host IP address or hostname.

2. <b>Creating the Administrator Account</b>
On the initial connection, the setup wizard will launch. Enter the administrative username and password to create the root authentication profile.

3. <b>Adding Monitoring Probes</b>
Open the monitoring configuration screen via "Add" in the upper-left of the dashboard. Define the Monitor Type (HTTP(s), TCP Port, Ping, etc.), Friendly Name, target URL/IP, interval (in seconds), retry count, and notification integrations (Slack, Discord, Webhooks, etc.) to initiate health checks.

## Troubleshooting
### 1. Host Port Conflict (EADDRINUSE)

If another service on the host is already occupying port 3001, the following bind error occurs upon starting the container:

```text
docker: Error response from daemon: driver failed programming external connectivity on endpoint uptime-kuma: Bind for 127.0.0.1:3001 failed: port is already allocated.
```

<b>Resolution Procedure:</b> Identify the process utilizing port 3001 on the host, or modify the exposed host port and restart the container.

```bash
# Check the process occupying the port
sudo ss -tulpn | grep :3001

# To start by mapping to a different host port (e.g., 8081)
docker run -d \
  --restart=always \
  -p 127.0.0.1:8081:3001 \
  -v uptime-kuma:/app/data \
  --name uptime-kuma \
  louislam/uptime-kuma:2
```

### 2. Insufficient Mount Directory Write Permissions

When bind-mounting a specific host directory (e.g., `-v /opt/uptime-kuma:/app/data`) instead of using a named volume, the container may immediately terminate (CrashLoopBackOff) due to SQLite open failures if the in-container process (such as UID 1000) lacks write permissions.

<b>Resolution Procedure:</b> Align the ownership of the host directory with the container execution user, or use a named volume (`-v uptime-kuma:/app/data`) to delegate permission management to the Docker daemon.

```bash
# Example of fixing permissions for bind mounts
stat -c "%u:%g %a %n" /opt/uptime-kuma
```

### 3. Dashboard Synchronization Failure Due to WebSocket Disconnection

When deployed behind a reverse proxy (such as NGINX or Traefik), if the configuration does not forward the `Upgrade` and `Connection` headers, dashboard metrics will fail to update in real time and a disconnection alert will be displayed. Verify that WebSocket pass-through settings are correctly configured on the reverse proxy.

## Verification Commands and Log Inspection

An example verification protocol log for confirming normal container operation is shown below:

```text
$ docker ps --filter name=uptime-kuma
CONTAINER ID   IMAGE                  COMMAND                  CREATED         STATUS                   PORTS                                       NAMES
4c9a87d0e1b2   louislam/uptime-kuma:2 "/usr/bin/dumb-init …"   2 minutes ago   Up 2 minutes (healthy)   127.0.0.1:3001->3001/tcp, :::3001->3001/tcp   uptime-kuma

$ ss -tulpn | grep 3001
tcp   LISTEN 0      4096         127.0.0.1:3001      0.0.0.0:*    users:(("docker-proxy",pid=14231,fd=4))
tcp   LISTEN 0      4096            [::]:3001         [::]:*    users:(("docker-proxy",pid=14238,fd=4))

$ curl -I http://localhost:3001
HTTP/1.1 200 OK
X-Powered-By: Express
Content-Type: text/html; charset=utf-8
Content-Length: 1042
ETag: W/"412-xxxxx"
Date: Tue, 15 Dec 2026 12:00:00 GMT
Connection: keep-alive
Keep-Alive: timeout=5
```

## Operational Considerations

While Uptime Kuma is a lightweight, self-contained monitoring tool, it relies on a single-instance SQLite database. As a result, I/O performance can become a bottleneck when the number of monitored targets exceeds several hundred or when probe intervals are configured to be extremely short (e.g., 1 second). As operational scale expands, monitoring the host machine's disk I/O latency and implementing periodic SQLite database `VACUUM` routines as well as backup strategies (such as volume snapshots) is recommended.

## Further reading

- [github.com · wiki](https://github.com/louislam/uptime-kuma/wiki)
- [Why api works and localhost fails inside Docker Compose](/en/p/docker-compose-networking-service-discovery/)
