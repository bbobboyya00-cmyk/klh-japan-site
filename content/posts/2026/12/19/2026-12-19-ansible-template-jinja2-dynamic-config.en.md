---
slug: "ansible-template-jinja2-dynamic-config"
date: 2026-12-19T10:26:34+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Which file does Ansible template validate?"
description: "A successful check of the installed configuration says little about a new template. Follow the arguments in a HAProxy task."
tags: ["Ansible", "HAProxy", "Configuration"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/jinja2/", "/tags/jinja2/page/1/"]
---

A successful check of the installed configuration says little about a new template. Follow the arguments in a HAProxy task.

## Pass the candidate file

This task excerpt assumes a complete configuration and the indicated HAProxy path on a test host. Supply the template, required access and matching handler separately.

```yaml
- name: Validate the complete HAProxy configuration
  ansible.builtin.template:
    src: haproxy.cfg.j2
    dest: /etc/haproxy/haproxy.cfg
    mode: '0640'
    validate: '/usr/sbin/haproxy -c -f %s'
  notify: Reload HAProxy
```

## Distinguish rejection from no change

Ansible substitutes the candidate path for %s. Hardcoding the installed path after -f would inspect the wrong file.

In staging, check that an invalid directive is rejected and the destination remains unchanged. Run a valid unchanged input again and inspect the changed flag.

Check syntax, handler outcome and service behavior separately. A fragment may require a validation wrapper that assembles its dependencies.

## Reproduce rejection without running HAProxy

Save the YAML as `test.yml` in an empty directory and run the Bash commands there. Check the path with `command -v grep` first. This validator is only for the one-line fixture. It cannot check HAProxy syntax.

```yaml
- hosts: localhost
  connection: local
  gather_facts: false
  tasks:
    - ansible.builtin.template:
        src: mode.j2
        dest: "{{ playbook_dir }}/mode.txt"
        mode: "0600"
        validate: "/usr/bin/grep -qx mode=on %s"
```

```bash
printf 'mode={{ value }}\n' >mode.j2
for value in on off on; do
  if ansible-playbook -i localhost, test.yml -e "value=$value"; then
    echo accepted
  else
    echo rejected
  fi
  cat mode.txt
done
```

Observed with ansible-core 2.18.6. The second run fails on purpose.

| Input | Changed | Failed | File on disk |
| --- | --- | --- | --- |
| on | 1 | 0 | mode=on |
| off | 0 | 1 | mode=on |
| on | 0 | 0 | mode=on |

The last two runs both report zero changes. Looking at the failure count and the destination file distinguishes a rejected candidate from identical input.

Further reading · [docs.ansible.com](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/template_module.html)

Related guide · [Why Ansible blockinfile inserts the same text twice](/en/p/ansible-idempotency-blockinfile-hosts-management/)
