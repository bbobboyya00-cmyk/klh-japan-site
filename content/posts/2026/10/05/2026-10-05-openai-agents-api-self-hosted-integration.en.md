---
title: "Reviewing the isolation of a self-hosted agent workspace"
slug: "openai-agents-api-self-hosted-integration"
date: 2026-10-05T10:12:35+09:00
draft: false
lastmod: 2026-12-19T06:00:00+09:00
image: ""
description: "Check process identity, session cleanup and reconnect behavior before running a worker on shared infrastructure."
categories: ["DevOps Logistics"]
tags: ["self-hosted-runner-사설-인프라-연동"]
author: "K-Life Hack"
---

Before granting a worker access to project files, decide which directory it may change, which user runs its processes and what must disappear at the end of the session. The examples below are deployment sketches. Check support for each command in your installed release.

Against this background, the OpenAI Agents API (released in public beta in September 2026) provides a "self-hosted" (`self_hosted`) execution environment model that delegates control plane orchestration functions to OpenAI while executing actual code execution and filesystem operations on self-managed infrastructure. This article explains the architectural design for safely and stably building this self-hosted environment, deployment procedures for `codex exec-server`, and network/security design for production operations.



---

## 1. Self-Hosted Architecture Connection Model

The core of the self-hosted execution environment lies in the "Outbound-only Connection" model between OpenAI's control plane and the agent execution nodes running within internal infrastructure.


The `codex exec-server` daemon deployed inside internal infrastructure establishes an outbound WebSocket connection (HTTPS/WSS) to OpenAI's servers without opening any external inbound ports. This makes it possible to securely receive tasks and return execution results without modifying firewall inbound rules.



```
┌────────────────────────────────────────────────────────────────────────┐
│                       OpenAI Control Plane (Cloud)                     │
│  - Session Orchestration                                               │
│  - Context Window Compaction                                           │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   ▲
                                   │ Outbound WSS (Port 443)
                                   │ (wss://codex-cloud-environments.chatgpt.com)
┌──────────────────────────────────┴─────────────────────────────────────┐
│                     Customer Private VPC / On-Premise                  │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │                      codex exec-server Daemon                    │  │
│  │  - Runs under restricted 'codex-runner' user                     │  │
│  │  - Executes local shell, python, and filesystem mutations        │  │
│  │  - Isolated from Master Application API Keys                     │  │
│  └──────────────────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────┘
```

### Credential Isolation Design

To ensure security, API key permissions are strictly isolated.



* <b>Master Application Key:</b> Retained by the application server to perform session creation and lifecycle management (requires `api.agents.read`, `api.agents.write`, and `api.responses.write` scopes). This key is never exposed inside the execution environment.
* <b>Environment Scope Key (CODEX_API_KEY):</b> An extremely restricted key used solely by `codex exec-server` to communicate with OpenAI's control plane. This key is not granted permissions for agent operations or model inference execution.

---

## 2. `codex exec-server` Deployment Procedures

Construct the execution daemon as a system service on a self-managed Linux server (assuming an Ubuntu 24.04 LTS environment).



### Step 1: Installing Dependency Packages and Creating a Dedicated User

For security reasons, the daemon must run under a dedicated user other than root.



```bash
# Set up Node.js LTS environment
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt-get install -y nodejs

# Create codex-runner user
sudo useradd -m -s /bin/bash codex-runner

# Install codex daemon as a global package
sudo npm install -g @openai/codex@alpha
```

### Step 2: Creating the systemd Service Definition

To ensure process persistence and automatic restart upon abnormal termination, create `/etc/systemd/system/codex-exec-server.service` as follows.



```ini
[Unit]
Description=Codex Execution Server Daemon
After=network.target

[Service]
Type=simple
User=codex-runner
Group=codex-runner
WorkingDirectory=/home/codex-runner
Environment=NODE_ENV=production
Environment=CODEX_API_KEY=sk-proj-env-restricted-token-here
ExecStart=/usr/bin/codex exec-server \
  --remote "https://api.openai.com/v1" \
  --environment-id "env_your_registered_environment_id"
Restart=always
RestartSec=5
LimitNOFILE=65536

[Install]
WantedBy=multi-user.target

```

```bash

bash
# Enabling and starting the service
sudo systemctl daemon-reload
sudo systemctl enable codex-exec-server
sudo systemctl start codex-exec-server

```

---

## Check the execution boundary

Treat the preceding configuration as an example. Verify the commands and flags against the installed release before enabling a service. Record the executable version and the service account in the deployment notes.

A useful first test is a disposable workspace containing a single marker file. Ask the worker to read it and write a second marker in the same directory. Confirm file ownership and cleanup after the session ends. Exclude production credentials and personal files from this test.

## Separate three failure modes

- A process that never starts points to the executable path, working directory or service permissions. Check the first startup error.
- A connection lost after a consistent idle interval suggests a proxy timeout. Compare the disconnect time with gateway logs.
- A session that starts but cannot write its output calls for checking the workspace mount and effective user. Preserve the isolation boundary while correcting access.

Before scaling, verify that a reconnect reaches the intended workspace and a new session cannot inherit files from the previous one.
