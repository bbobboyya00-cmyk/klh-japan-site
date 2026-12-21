---
slug: "ansible-idempotency-blockinfile-hosts-management"
date: 2026-08-21T10:06:03+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Why Ansible blockinfile inserts the same text twice"
description: "Compare the second run with identical input. Reusing one marker across loop entries can overwrite a block, while changing the marker between runs can append another copy."
tags: ["Ansible", "Configuration"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/blockinfile/", "/tags/blockinfile/page/1/", "/tags/idempotency/", "/tags/idempotency/page/1/"]
---

Two failures look similar in a play recap. A block may grow a new copy on every run, or the last service may replace all earlier services. In the first case Ansible cannot find the previous boundaries. In the second, multiple items share the same boundaries.

## Run twice with identical input

Save `play.yml` in an empty directory. The only target file is the adjacent `sample.conf`. This test needs neither elevated privileges nor an inventory of live machines.

```yaml
- hosts: localhost
  connection: local
  gather_facts: false
  tasks:
    - ansible.builtin.blockinfile:
        path: "{{ playbook_dir }}/sample.conf"
        create: true
        mode: "0600"
        marker: "# {mark} service {{ item }}"
        block: "name={{ item }}"
      loop: [web, worker]
```

```bash
ansible-playbook -i localhost, play.yml
ansible-playbook -i localhost, play.yml
cat sample.conf
```

With ansible-core 2.18.6 the first recap showed `changed=1` and the second showed `changed=0`. The recap counts changed tasks. The one task wrote both blocks.

```text
# BEGIN service web
name=web
# END service web
# BEGIN service worker
name=worker
# END service worker
```

## Remove the service name from the marker

In a second empty directory we used `marker: "# {mark} service"` and repeated the two runs. The second recap still showed `changed=1`. Only `name=worker` survived. On each run web replaced worker, then worker replaced web again. Comparing the file before and after the second run alone would miss both writes.

Removing `{mark}` itself or putting a changing timestamp in the marker creates a different risk. The module may no longer recognize the previous boundaries and insert another copy.

## Repair on a copy first

Match every opening and closing marker to a service. Choosing a new marker does not remove the old block. Review the diff on a copy, preserve unmanaged lines and check that the second run reports no changes.

## References and next steps

- [Ansible · blockinfile marker](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/blockinfile_module.html)
- [Which file does Ansible template validate?](/en/p/ansible-template-jinja2-dynamic-config/)
