---
title: "Nginx and Kong on Ubuntu: should you strip the /api/ prefix?"
slug: "ubuntu-nginx-kong-reverse-proxy"
date: 2026-12-09T10:26:06+09:00
draft: false
image: ""
description: "Compare proxy_pass with and without a trailing slash, then trace 404, 502 and 504 responses."
categories: ["Linux System Admin"]
tags: ["nginx", "kong-gateway", "ubuntu-24-04", "reverse-proxy", "systemd"]
author: "K-Life Hack"
---

Kong can return a 404 even when both servers are healthy. Start with a request for /api/items and write down the exact path Kong should receive. This example assumes Ubuntu 24.04 and a Kong listener on the same host.

```
+---------------------------------------+
                      |       Client / Web Browser            |
                      +-------------------+-------------------+
                                          |
                        HTTP Requests (Port 80)
                                          |
                                          v
                      +-------------------+-------------------+
                      |      Web Server: "web-server"         |
                      |          Nginx (Stable)               |
                      +---------+-------------------+---------+
                                |                   |
                 Path: "/"      |                   | Path: "/api/*"
                 (Static Files) |                   | (Reverse Proxy)
                                v                   v
     +--------------------------+----+     +--------+--------------------------+
     | Static Storage Root           |     | Upstream API Gateway              |
     | /usr/share/nginx/html         |     | Host: kong-gw:8000                |
     | (index.html, bundles, assets) |     | (Kong Gateway 3.9.5)              |
     +-------------------------------+     +--------+--------------------------+
                                                    |
                                                    | Internal Microservice Routing
                                                    v
                                           +--------+--------------------------+
                                           | Enterprise WAS / Applications     |
                                           | + OpenTelemetry Tracing           |
                                           +-----------------------------------+
```

## Identify the installed build

```sh
apt-cache policy nginx
nginx -v
sudo nginx -t
```

Compare the installed and candidate package sources before changing repositories. Follow the [official Ubuntu instructions](https://nginx.org/en/linux_packages.html#Ubuntu) for the release in use. Confirm the active configuration includes your file.

## Does Kong expect the /api/ prefix?

For a local test with Kong listening on loopback port 8000, put this upstream in the http context and the location inside the matching server.

```nginx
upstream api_gateway {
    server 127.0.0.1:8000;
    keepalive 32;
}
```

```nginx
location /api/ {
    proxy_http_version 1.1;
    proxy_set_header Connection "";
    proxy_set_header Host $host;
    proxy_pass http://api_gateway;
}
```

With this simple location, a request for /api/items retains its prefix. Adding a trailing slash to the proxy_pass URL replaces the matching prefix with /, sending /items instead. Compare the path against the Kong route and its own prefix handling. If routing depends on a host name, send the same Host header to both listeners during testing.

## Diagnose by status

- 404: compare host and path at both layers.
- 502: check the upstream listener and the Nginx error log. Loopback inside a container refers to that container.
- 504: compare gateway and application timings before extending timeouts.

Run the configuration test again before reloading. Verify a static file and a known API route separately, keeping the prior configuration available for rollback.

[Nginx proxy_pass](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_pass)
