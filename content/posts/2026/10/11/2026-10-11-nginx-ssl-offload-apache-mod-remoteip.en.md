---
slug: "nginx-ssl-offload-apache-mod-remoteip"
date: 2026-10-11T10:07:10+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "When Apache logs only the NGINX address"
description: "Compare the connection peer and forwarded address. Limit trust to known proxy hops and never treat a client-supplied forwarding header as proof of identity."
tags: ["NGINX", "Reverse-Proxy", "Apache", "Logging"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/mod_remoteip/", "/tags/mod_remoteip/page/1/"]
---

When every Apache request appears to come from one IP, log the connection peer and the interpreted client separately. The two fields tell you whether you counted the proxy or observed an actual concentration of requests.

## Limit trust to one known peer

The lab path is client, NGINX, then Apache 2.4. NGINX receives external connections directly and the backend already accepts traffic only from that proxy. A CDN in front or clients using private addresses require separate trust decisions.

These are fragments. Replace the documentation address with the actual proxy address seen by Apache. Select a dedicated writable log path.

```nginx
# Inside the existing NGINX location
proxy_set_header X-Forwarded-For $remote_addr;
```

```apache
# Inside the Apache virtual host with mod_remoteip loaded
RemoteIPHeader X-Forwarded-For
RemoteIPTrustedProxy 192.0.2.10
LogFormat "peer=%{c}a client=%a status=%>s" peercheck
CustomLog logs/peercheck.log peercheck
```

At this single edge NGINX overwrites an incoming forwarding header. Review inheritance of `proxy_set_header` and preserve necessary settings such as Host at the same level.

## Read two fields for one request

Run `nginx -t` and `apachectl configtest` on the complete configurations before applying them in staging. Send an ordinary request and compare the result with these illustrative cases.

| Peer | Client | Interpretation |
| --- | --- | --- |
| 192.0.2.10 | 198.51.100.24 | The connection peer and forwarded address are distinguishable |
| 192.0.2.10 | 192.0.2.10 | Check header delivery, trust configuration and the actual route |
| Unexpected | Any | Investigate other intermediaries or direct access first |

`%{c}a` identifies the peer. `%a` reflects address processing by the module. The change can affect `Require ip`, so verify access decisions before and after the change. Remove temporary logging after the test and keep identifying data private.

## References and next steps

- [Apache · mod_remoteip](https://httpd.apache.org/docs/2.4/mod/mod_remoteip.html)
- [NGINX · proxy_set_header](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_set_header)
- [Why the upstream sees an internal Host after NGINX forwarding](/en/p/nginx-proxy-pass-host-header-preservation/)
- [Resolve an Apache and NGINX listener conflict on Rocky Linux](/en/p/nginx-reverse-proxy-apache-rocky-linux/)
