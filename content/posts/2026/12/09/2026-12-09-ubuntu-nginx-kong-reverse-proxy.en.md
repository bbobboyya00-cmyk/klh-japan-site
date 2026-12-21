---
slug: "ubuntu-nginx-kong-reverse-proxy"
date: 2026-12-09T10:26:06+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Which path reaches Kong, /items or /api/items?"
description: "A request to /api/items reaches NGINX but fails route matching at Kong. Trace the effect of one trailing slash before editing either service."
tags: ["NGINX", "Reverse-Proxy", "HTTP"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/kong/", "/tags/kong/page/1/"]
---

A request to /api/items reaches NGINX but fails route matching at Kong. Trace the effect of one trailing slash before editing either service.

## Trace one request through two configurations

Assume a plain prefix location without variables or rewrites. These alternatives cannot coexist in the same server because their locations are identical.

```nginx
location /api/ {
    proxy_pass http://kong:8000/;
}

# Alternative in a separate configuration
location /api/ {
    proxy_pass http://kong:8000;
}
```

## Compare with the route definition

The first target includes the URI /. It replaces the matched /api/ prefix, so Kong receives /items.

The second target has no URI component. Kong receives /api/items. This distinction matters if the route requires /api.

Match access logs by request ID. If Kong already selected a route, check the path received by the application. A 404 alone cannot identify the responding layer.

Further reading · [nginx.org](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)

Related guide · [Why the upstream sees an internal Host after NGINX forwarding](/en/p/nginx-proxy-pass-host-header-preservation/)
