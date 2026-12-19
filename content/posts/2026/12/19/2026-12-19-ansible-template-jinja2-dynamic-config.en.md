---
title: "Implementation and Verification of Dynamic Configuration Management Using the Ansible template Module and Jinja2"
slug: "ansible-template-jinja2-dynamic-config"
date: 2026-12-19T10:26:34+09:00
draft: false
image: ""
description: "Implementation notes on dynamic configuration distribution using Ansible's template module and Jinja2. Covers selection criteria versus copy/lineinfile, atomic syntax validation using the validate option, and verification procedures for handler orchestration."
categories: ["Linux System Admin"]
tags: ["haproxy"]
author: "K-Life Hack"
---

In infrastructure automation, managing environmental differences across target hosts (such as interface IPs, listener ports, and cluster node membership) manually or via static scripts causes configuration drift and human error as node counts increase. To address dynamic configuration requirements that cannot be resolved through simple static file distribution alone, combining Ansible's `ansible.builtin.template` module with the Jinja2 template engine provides a standard approach for achieving safe and reproducible configuration convergence.


This article outlines the module selection criteria for configuration management, patterns for writing dynamic syntax with Jinja2, and the control structures for handlers and the `validate` parameter to proactively prevent inconsistent configurations from crashing daemons.



## 1. File Manipulation Module Selection Matrix

When designing configuration management tasks, failing to clearly distinguish the role boundaries between `copy`, `template`, and `lineinfile` leads to playbook complexity and a loss of idempotence.



| Module | Primary Use Case | Operational Characteristics | Anti-Pattern | 
| :--- | :--- | :--- | :--- |
| `ansible.builtin.copy` | Direct transfer of static files, scripts, and binaries | Syncs local files directly to target nodes without variable interpolation | Use for configuration files containing environment-dependent IPs or ports |
| `ansible.builtin.template` | Dynamic configuration file generation based on environment variables and inventory data | Compiles Jinja2 syntax on the control node and transfers rendered results | Use for large binaries or static assets where variable evaluation is unnecessary |
| `ansible.builtin.lineinfile` | Adding, modifying, or removing a single directive within an existing file | Uses regular expressions (`regexp`) to atomically rewrite specific lines only | Constructing entire configuration files spanning dozens of lines (causes conflicts and drift) |

## 2. Implementation Structure of Jinja2 Templates

Jinja2 handles dynamic payloads primarily using three delimiters:



- `{{ ... }}`: Outputs variables, fact values (`ansible_facts`), and filter expressions
- `{% ... %}`: Control flow such as loops (`for ... endfor`) and conditionals (`if ... endif`)
- `{# ... #}`: In-template comments (stripped during compilation; not rendered in destination files)

### Dynamic Generation Example for an HAProxy Backend Pool

Here is an example template configuration (`templates/haproxy.cfg.j2`) that iterates over the IP addresses and hostnames of hosts belonging to a specific inventory group (`webservers`) to automatically generate a load balancer configuration file.



```jinja2
# {{ ansible_managed }}
frontend web_front
    bind *:{{ web_port | default(80) }}
    mode http
    default_backend web_back

backend web_back
    mode http
    balance roundrobin
{% for host in groups['webservers'] %}
    server {{ hostvars[host]['inventory_hostname'] }} {{ hostvars[host]['ansible_default_ipv4']['address'] }}:8080 check
{% endfor %}
```

#### Key Implementation Points in Template Design

- Prepending `# {{ ansible_managed }}` explicitly marks the file as managed by Ansible, deterring direct manual edits on target servers.
- Specifying the `default` filter (e.g., `{{ web_port | default(80) }}`) prevents fatal playbook aborts in the event that inventory variables are missing.
- Cross-node facts (`ansible_default_ipv4`) are referenced via `hostvars[host]` to dynamically synchronize the pool configuration.

## 3. Atomic Validation (validate) and Handler Integration

The most severe failure risk when deploying configuration files is placing a file containing syntax errors, which causes the service daemon to crash upon restart. Using Ansible's `validate` directive deploys the rendered file to a temporary location on the target node and executes a validation command against it. Only when the validation command returns an exit code of `0` is the file atomically moved to overwrite the production path.



```yaml
- name: Deploy dynamic web server configuration
  hosts: webservers
  become: true
  tasks:
    - name: Render and validate nginx virtualhost configuration
      ansible.builtin.template:
        src: templates/app.conf.j2
        dest: /etc/nginx/conf.d/app.conf
        owner: root
        group: root
        mode: '0644'
        backup: true
        validate: 'nginx -t -c %s'
      notify: Reload nginx

  handlers:
    - name: Reload nginx
      ansible.builtin.service:
        name: nginx
        state: reloaded
```

### Implementation Considerations

- <b>Permission specification (`mode`)</b>: Always wrap the value in single quotes as a string, such as `'0644'`. Specifying a raw unquoted number risks incorrect octal-to-decimal conversion depending on how the YAML parser interprets it.
- <b>Behavior of the `%s` token</b>: Ansible automatically replaces `%s` within the `validate` parameter with the absolute path of the temporary file. Do not hardcode custom scripts or paths in place of this token.
- <b>Handler coupling</b>: `notify` is triggered only when a configuration value change occurs (`changed: true`) within the task, suppressing unnecessary daemon reloads and maintaining idempotence.

## Troubleshooting

### 1. File Dependency Resolution Error During `validate` Task Execution

When running a syntax check for services like Nginx (`nginx -t -c %s`), specifying the standalone temporary file (`%s`) may cause the task to fail with an error indicating that `events` or `http` blocks are missing (`nginx: [emerg] "server" directive is not allowed here`).



- <b>Cause</b>: When `%s` is passed directly as the main configuration file (`-c`), Nginx evaluates it at the root context level; thus, syntax validation for an include configuration (`/etc/nginx/conf.d/*.conf`) cannot succeed in isolation.
- <b>Workaround</b>: When validating an included configuration file, specify a wrapper script that performs the test via the main `nginx.conf`, or use a testing approach that temporarily preserves the full context syntax as shown below:

```yaml
validate: '/usr/sbin/nginx -t -q'
```

*Note: Either validate the main configuration as a whole, or use this with standalone tools like `visudo` or `sshd` as shown below.



```yaml
# For SSH configuration
validate: 'sshd -t -f %s'

# For sudoers configuration
validate: 'visudo -cf %s'
```

### 2. Undefined Variable Error Due to Missing Facts (KeyError)

When referencing `hostvars[host]['ansible_default_ipv4']`, the playbook aborts with an error if facts have not been gathered for the target host.



- <b>Cause</b>: The target host is configured with `gather_facts: false`, or the target hosts are not part of the same execution batch, leaving the fact cache empty.
- <b>Workaround</b>: Explicitly gather facts for all target hosts at the start of the playbook, or implement a fallback using nested `default` filters.

## Post-Deployment State Verification Procedures

After applying configuration changes, audit whether the file was deployed correctly on the target node and verify that the service is running without syntax errors.



```text
# Check configuration file rendering results
$ ansible webservers -m command -a "cat /etc/nginx/conf.d/app.conf"
web01 | CHANGED | rc=0 &gt;&gt;
# Ansible managed
server {
    listen 8080 default_server;
    server_name web01;
    root /var/www/html;
}

# Verify Nginx service operational status and syntax
$ ansible webservers -m command -a "nginx -t"
web01 | CHANGED | rc=0 &gt;&gt;
nginx: the configuration file /etc/nginx/nginx.conf syntax is ok
nginx: configuration file /etc/nginx/nginx.conf test is successful

$ ansible webservers -m command -a "systemctl is-active nginx"
web01 | CHANGED | rc=0 &gt;&gt;
active
```

## Operational Notes

Safely maintaining dynamic configurations requires strict attention to detail at the task level. Designing systems to minimize configuration incidents caused by automation requires combining quoted permission strings (`'0644'`), undefined variable guards via Jinja2's `default` filter, and automated pre-deployment syntax checks using `validate`.

