---
slug: "ansible-nginx-reverse-proxy-letsencrypt"
date: 2026-09-29T10:18:31+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Separate first issuance from NGINX renewal in Ansible"
description: "A new host cannot load certificates that do not exist yet. Verify the HTTP challenge route first, then enable TLS after issuance. Check existing timers before adding cron."
tags: ["Ansible", "NGINX", "Reverse-Proxy", "Certbot", "TLS"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/letsencrypt/", "/tags/letsencrypt/page/1/"]
---

On a new host, a TLS configuration that names a missing certificate can fail `nginx -t` before the HTTP challenge route ever becomes active. Replacing a live TLS site with an HTTP-only template on every renewal creates the opposite risk.

## Decide whether this is a first install

Check both certificate and key paths on the managed host. If only one exists, stop and inspect symlinks and permissions. If the host already serves TLS, verify the active paths before allowing any bootstrap task to replace its configuration.

For a new HTTP-01 installation using webroot, this example belongs inside the port 80 server. Ansible owns the configuration and Certbot obtains the certificate without rewriting the virtual host.

```nginx
location ^~ /.well-known/acme-challenge/ {
    root /var/www/acme;
    try_files $uri =404;
}
```

## Complete the reload before requesting validation

1. Place a short test string at `/var/www/acme/.well-known/acme-challenge/probe-73`. Check the complete configuration and let the reload finish. A notified Ansible handler may still be pending when the next task starts. Remember that `meta: flush_handlers` runs other pending handlers too.
2. Replace `example.org` with a test domain you control and request the file from outside the network.

```bash
curl -sS --max-time 10 -i http://example.org/.well-known/acme-challenge/probe-73
```

Expect 200 and the exact string. For 404 check the root and file path. For unrelated HTML inspect virtual host selection and proxying. For 301 check redirects at server scope. Verify every serving node and clean up the probe file.

## What stays in place for renewal

Test initial issuance against staging before obtaining a production certificate. Validate the TLS configuration before switching it on. Keep the challenge route on subsequent runs and reuse the existing renewal scheduler. A zero exit from `certbot renew` can also mean nothing was due. Use a deploy hook after successful renewal to check and reload the configuration, then compare the expiry served to an external client.

## References and next steps

- [Let’s Encrypt · HTTP-01](https://letsencrypt.org/docs/challenge-types/)
- [Certbot · Renewals](https://eff-certbot.readthedocs.io/en/stable/using.html#renewing-certificates)
- [Ansible · Handlers](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_handlers.html)
- [Check existing Certbot schedules before adding a second one on Ubuntu](/en/p/ubuntu-letsencrypt-apache-ssl/)
- [Certbot renewed on EC2, but visitors still see the old certificate](/en/p/aws-ec2-certbot-ssl-setup/)
