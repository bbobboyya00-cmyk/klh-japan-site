---
title: "Certbot renewed on EC2, but visitors still see the old certificate"
slug: "aws-ec2-certbot-ssl-setup"
date: 2026-10-31T10:59:12+09:00
draft: false
image: ""
description: "Compare the certificate served to clients with the file on EC2 to separate renewal from deployment."
categories: ["Linux System Admin"]
tags: ["Certbot", "AWS", "TLS"]
author: "K-Life Hack"
lastmod: 2026-12-19T17:55:00+09:00
aliases: ["/tags/ec2/", "/tags/ec2/page/1/"]
---

Start by locating TLS termination. A load balancer in front of EC2 may serve its own certificate. A successful renewal on the instance alone cannot tell you what a visitor received.

## Inspect the public endpoint

Use Bash and OpenSSL. Replace example.com with a host you administer. The servername option supplies the requested hostname during the handshake.

```bash
host=example.com
set -o pipefail
openssl s_client -connect "${host}:443" -servername "$host" </dev/null 2>/dev/null |
  openssl x509 -noout -subject -issuer -dates -fingerprint -sha256
```

Read notAfter for expiry and compare SHA-256 fingerprints to identify the certificate. If output is empty, remove 2>/dev/null to see connection errors. This inspection does not establish chain or hostname trust.

## Compare the file on EC2

Run certbot certificates with appropriate access. Substitute its Certificate Path below. No private key is needed.

```bash
openssl x509 -in /etc/letsencrypt/live/example.com/fullchain.pem -noout -dates -fingerprint -sha256
```

- Both old? Check the renewal log for that domain. For HTTP-01, verify external reachability of the challenge path on port 80.
- Only the file is new? Check the TLS endpoint, configured certificate path and the result of the last server reload, in that order.
- Different fingerprints across connections? Check for multiple endpoints or certificate types before concluding a rollout failed.

After a change, repeat the comparison with the same hostname and client settings. Record the time, endpoint and expiry.

## References

- [Let's Encrypt · Challenge types](https://letsencrypt.org/docs/challenge-types/)
- [Certbot · User guide](https://eff-certbot.readthedocs.io/en/stable/using.html)
