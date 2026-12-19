---
slug: "linux-nohup-sighup-process-persistence"
date: 2026-10-01T10:14:29+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Find the output of a job started with nohup"
description: "Check stdout and stderr separately before disconnecting. Backgrounding with & does not provide restart supervision if the process exits."
tags: ["nohup", "sighup", "linux-process"]
lastmod: 2026-12-19T18:15:00+09:00
---

Check stdout and stderr separately before disconnecting. Backgrounding with & does not provide restart supervision if the process exits.

> Logs and figures below illustrate how to interpret the output. Values vary by environment.

## Process Structure and SIGHUP Propagation Mechanism

When logging into a Linux system via an SSH client, the OS assigns an interactive shell as the session leader. Executing a command within this shell spawns a child process through the `fork()` and `exec()` system calls, placing it in the same process group.

```
[ SSH Terminal Session ]
            │
    (Session Leader Created)
            │
        [ Shell ]
            │ (fork / exec)
            ▼
   [ Child Process Group ]
            │
   ┌────────┴────────┐
   │ SSH Disconnect / TTY Detach │
   └────────┬────────┘
            │
            ▼
     Send SIGHUP (Signal 1)
            │
   ┌────────┴────────┐
   │                 │
Without nohup     With nohup
   │                 │
   ▼                 ▼
Default action:    Ignored via SIG_IGN
Process terminated   │
                     ▼
            Orphan Process Created
                     │
                     ▼
           Adopted by PID 1 (systemd)
           (Background Persistence)
```

### 1. SIGHUP (Signal ID 1) Generation

When the controlling terminal is disconnected, the kernel detects the termination of the session leader and broadcasts `SIGHUP` (Signal 1) to all processes belonging to the corresponding process group. Under POSIX standards, the default action for a process receiving `SIGHUP` is termination.

### 2. Signal Handler Modification via nohup

The `nohup` command modifies the signal handler table (Signal Vector) at the kernel level before executing the target binary, setting the action for `SIGHUP` to `SIG_IGN` (Signal Ignore). Consequently, even if the parent shell terminates and `SIGHUP` is delivered, the signal is discarded and the process continues execution.

### 3. Parent Process Reparenting

Orphaned processes resulting from the destruction of the parent shell have their parent process (PPID) automatically reparented by the Linux kernel to the initialization process, `PID 1` (`systemd` or `init`). At this stage, the process transitions into a daemon-type process completely detached from terminal dependencies.

---

## Execution Command Structure in Operational Environments

To safely maintain background execution in production environments, detaching standard input/output streams and unifying error logging are essential.

```bash
nohup java -jar my-application.jar > app.log 2>&1 &
```

### Parameter Breakdown of Command Components

| Parameter / Syntax | Technical Function and Explanation |
| :--- | :--- |
| `nohup` | Registers the signal handler for `SIGHUP` as `SIG_IGN` before target binary execution. |
| `java -jar my-application.jar` | The target process command to execute. |
| `> app.log` | Redirects standard output (`stdout` / file descriptor 1) to the specified log file. |
| `2>&1` | Merges the output destination of standard error (`stderr` / file descriptor 2) into the standard output (1) stream. |
| `&` | Moves the process to the background job table at the shell job control layer, releasing standard input (`stdin`). |

<b>Note (Stream Integration):</b><br/>If `2>&1` is omitted, error logs such as fatal application stack traces will not be recorded in the file, potentially causing a loss of evidence during failure analysis.

---

## Verification Protocol and Terminal Output Logs

This is a verification protocol to confirm whether the process has been correctly detached from the controlling terminal and reparented to PID 1.

```text
$ nohup java -jar my-application.jar > app.log 2>&1 &
[1] 48291

$ pgrep -f my-application.jar
48291

$ ps -ef | grep my-application.jar
appuser    48291 39102  2 14:00 pts/0    00:00:05 java -jar my-application.jar

$ exit
logout
Connection to 192.168.1.50 closed.

# (Re-connect via SSH to verify process status)
$ ps -ef | grep my-application.jar
appuser    48291     1  1 14:01 ?        00:00:12 java -jar my-application.jar

$ ss -tulpn | grep 8080
tcp   LISTEN 0      100              *:8080            *:*    users:(("java",pid=48291,fd=7))

$ curl -I http://localhost:8080/health
HTTP/1.1 200 OK
Content-Type: application/json
Date: Thu, 01 Oct 2026 14:02:00 GMT
```

In checking execution results, if the `TTY` column changes from `pts/0` to `?` and the `PPID` (parent PID) changes from the Shell's PID (39102) to `1`, terminal detachment is complete.

---

## Troubleshooting
### 1. Port Conflicts and Duplicate Execution (java.net.BindException)

Because background processes do not accept standard input, manual termination via `Ctrl + C` or similar means is not possible. Attempting a restart while the process remains lingering will trigger a port binding error.

<b>Remediation Workflow:</b>

1. Identify PID of running process:

   ```bash
   pgrep -f my-application.jar
   ```

2. Send graceful termination signal (`SIGTERM` / Signal 15):

   ```bash
   kill -15 48291
   ```

3. Apply forced termination signal (`SIGKILL` / Signal 9) if resource release fails to complete:

   ```bash
   kill -9 48291
   ```

### 2. Process Termination by OOM Killer

While `nohup` configures the process to ignore `SIGHUP` (Signal 1), the `SIGKILL` (Signal 9) sent by the Linux OOM Killer upon OS kernel memory exhaustion is non-catchable. If a process suddenly disappears without error logs being recorded in `nohup.out`, inspect the kernel ring buffer.

```bash
dmesg -T | grep -i oom
```

### 3. Mitigating Disk Space Exhaustion

Set retention and rotation limits while keeping error output available for diagnosis.

```bash
nohup java -jar my-application.jar > /dev/null 2>&1 &
```

---

## Execution Model Comparison

| Item | Simple Background Execution (`&`) | `nohup` + `&` | `systemd` Service Registration |
| :--- | :--- | :--- | :--- |
| <b>Prompt Return</b> | Immediate | Immediate | Immediate |
| <b>SIGHUP Tolerance</b> | None (terminates on terminal disconnect) | Yes (ignores signal) | Yes (full process management) |
| <b>Parent PID Transition</b> | Retains PID of execution shell | Reparented to `PID 1` | Placed directly under `PID 1` |
| <b>Auto-start on OS Reboot</b> | Unsupported | Unsupported | Supported (`systemctl enable`) |
| <b>Auto-restart on Crash</b> | Unsupported | Unsupported | Supported (`Restart=always`) |
| <b>Recommended Use Case</b> | Temporary local tasks | Simple background execution in test environments | Persistent microservices in production environments |

---

## Operational Notes

The execution model using `nohup` and `&` is an effective, lightweight method to rapidly detach processes from a terminal. However, in production environments where automatic recovery upon OS reboot, dependency control, and automatic restart on process failure are required, transitioning to daemon management via a `systemd` unit file (`/etc/systemd/system/*.service`) should be considered. Selecting appropriate signal handling and lifecycle management tailored to operational requirements directly impacts infrastructure stability.

## Further reading

- [man7.org · nohup.1](https://man7.org/linux/man-pages/man1/nohup.1.html)
- [Nginx still serves traffic after a failed reload. Should you restart it?](/en/p/systemd-nginx-auto-restart-slack-notification/)
