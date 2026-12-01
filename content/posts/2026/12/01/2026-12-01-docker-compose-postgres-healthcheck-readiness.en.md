---
title: "DB Startup Control in Docker Compose v2 Using pg_isready and healthcheck"
slug: "docker-compose-postgres-healthcheck-readiness"
date: 2026-12-01T10:24:25+09:00
draft: false
image: ""
description: "Explains the architecture for resolving application connection refusal (ECONNREFUSED) immediately after DB container startup in Docker Compose environments using pg_isready and the depends_on service_healthy condition."
categories: ["DevOps Logistics"]
tags: ["docker-compose-healthcheck"]
author: "K-Life Hack"
---

When operating multi-container architectures with Docker Compose, relying solely on simple dependency definitions frequently leads to `ECONNREFUSED` errors or connection timeouts on the application side during database cold starts. A clear time lag exists between the point when the container engine starts the process and its state transitions to `running`, and the point when the internal database engine (such as PostgreSQL) opens a TCP socket and becomes ready to accept connections. This article explains configuration design to decouple process startup order control from service-level availability detection, thereby eliminating socket connection refusals during startup.



## Limitations of Simple `depends_on` Syntax

The traditional array-format `depends_on` declaration controls only the creation order of container processes.



```yaml
# Controls only the process startup order (does not guarantee service readiness)
depends_on:
  - db
```

With this configuration, Compose starts the `app` container immediately after the `db` container process has started. However, while PostgreSQL inside the `db` container is initializing data files, performing crash recovery, or loading internal settings, socket connections to TCP port 5432 will be refused. As a result, the application fails to start and enters a crash loop.



## Dependency Condition Types and Enhancements in Docker Compose v2

Docker Compose v2 resolves this timing issue by allowing detailed conditions (`condition`) to be specified under `depends_on`.



1. `service_started`: Considers the dependency satisfied as soon as the container process starts (equivalent to the traditional array syntax).
2. `service_healthy`: Blocks startup of the dependent container until the `healthcheck` declared on the target service transitions to success (the `healthy` state).
3. `service_completed_successfully`: Waits until the target container completes successfully (exit code 0) (for one-shot containers used in data migration or seeding operations).

To wait for database readiness, `service_healthy` must be used.



## Implementation Details in `compose.yaml`

Below is an example configuration built to production specification, combining the `postgres:18` image with the `pg_isready` utility. It is properly structured, including variable escaping (`$$`) during Compose variable evaluation.



```yaml
services:
  db:
    image: postgres:18
    environment:
      POSTGRES_USER: appuser
      POSTGRES_PASSWORD: change-this-password
      POSTGRES_DB: appdb
    volumes:
      - db_data:/var/lib/postgresql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]
      interval: 10s
      timeout: 5s
      retries: 5
      start_period: 30s

  app:
    build: .
    environment:
      DATABASE_HOST: db
      DATABASE_PORT: "5432"
      DATABASE_NAME: appdb
      DATABASE_USER: appuser
      DATABASE_PASSWORD: change-this-password
    depends_on:
      db:
        condition: service_healthy

volumes:
  db_data:
```

### Healthcheck Parameter Roles and Cautions

- 🛠️ <b>`pg_isready`</b>: A lightweight command that checks whether the PostgreSQL server can accept network connections. Note that it does not verify table existence or migration completion.
- 💡 <b>`$${POSTGRES_USER}`</b>: Escaped with `$$` to prevent host environment variable substitution when parsing the Compose configuration file, allowing the variable to be evaluated inside the container shell.
- 💡 <b>`start_period: 30s`</b>: A grace period accounting for disk IOPS drops or data initialization during initial startup. Healthcheck failures during this window do not count toward the retry threshold.
- ⚠️ <b>Avoiding Destructive Operations</b>: Executing `docker compose down -v` in an environment with persistent volumes permanently deletes all volume data; therefore, using the `-v` flag during operations is strictly prohibited.

## Verification Steps and Response Confirmation

After modifying the configuration, confirm syntax validity before deploying the container group.



### Syntax Verification and Startup

```bash
docker compose config -q
docker compose up -d
```

### Status Transition Monitoring Logs

The status transition pattern when running `docker compose ps` is as follows:



```text
NAME            IMAGE         COMMAND                  SERVICE   CREATED         STATUS                    PORTS
project-db-1    postgres:18   "docker-entrypoint.s…"   db        5 seconds ago   Up 4 seconds (starting)   5432/tcp
```

Once the `pg_isready` check passes, the status changes to `healthy`, and creation and startup of the `app` container begin immediately.



```text
NAME            IMAGE         COMMAND                  SERVICE   CREATED          STATUS                    PORTS
project-db-1    postgres:18   "docker-entrypoint.s…"   db        20 seconds ago   Up 19 seconds (healthy)   5432/tcp
project-app-1   project-app   "docker-entrypoint.s…"   app       1 second ago     Up 1 second               8080/tcp
```

## Troubleshooting

### 1. DB Is Stuck in `unhealthy` State and Application Does Not Start

To inspect healthcheck logs, retrieve detailed internal status in JSON format.


Linux / macOS:



```bash
docker inspect --format '{{json .State.Health}}' $(docker compose ps -q db)
```

PowerShell:



```powershell
# Get the container ID for the 'db' service
$id = docker compose ps -q db
# Inspect the health status of the container and output it in JSON format
docker inspect --format '{{json .State.Health}}' $id
```

By examining the `Output` and `ExitCode` within the `Log` array of the output, you can identify causes such as `POSTGRES_USER` mismatches, password settings, or socket binding issues.



### 2. DB Is `healthy` but Name Resolution Errors Occur on the Application Side

It is common for the connection target hostname in the application's environment variables to be set to `localhost`. In inter-container communication, the Compose service name (such as `db` in the example above) must be specified as the DNS name. If the application's `DATABASE_HOST` is set to `localhost`, it attempts to connect to its own container, resulting in connection refusal.



### 3. Limitations Regarding Post-Startup Database Failures

⚠️ `condition: service_healthy` is a feature intended <b>strictly for startup-time dependency control</b>. If the PostgreSQL process crashes after system startup, Compose will not automatically restart the `app` container. Implement connection retry logic and automatic connection pool reconnection mechanisms on the application side.


💡 Note that starting in Docker Compose v2.17.0, specifying `restart: true` within `depends_on` allows dependent services to restart together during explicit Compose commands, but it does not remediate runtime process crashes.



## Key Takeaways

1. Operation design must strictly distinguish between container state (`running`) and internal service operational readiness (`ready`).
2. Combining a `pg_isready` healthcheck with `condition: service_healthy` reliably prevents startup connection errors (`ECONNREFUSED`).
3. Because healthchecks function as a startup gate, application-side reconnection logic must be implemented in parallel to handle socket disconnections during production operations.