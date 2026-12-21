---
slug: "apache-tomcat-mod-proxy-integration"
date: 2026-09-23T10:20:39+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Tomcat works behind Apache until login redirects to a 404"
description: "If the landing page works but login fails, trace the initial proxy mapping and the following redirect as separate requests."
tags: ["Reverse-Proxy", "Apache", "HTTP"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/tomcat/", "/tags/tomcat/page/1/"]
---

If the landing page works but login fails, trace the initial proxy mapping and the following redirect as separate requests.

## Trace one path mapping

This excerpt assumes Apache and Tomcat share a host. It illustrates path mapping only.

```apache
ProxyPass        "/app/" "http://127.0.0.1:8080/service/"
ProxyPassReverse "/app/" "http://127.0.0.1:8080/service/"
```

## Read the next browser request

The public /app/login maps to /service/login. For an immediate 404, compare the upstream log with the deployed servlet context.

For a 302, inspect Location and the next path in the browser. An internal hostname suggests checking the ProxyPassReverse match.

If a link or script navigates back to /service/, check the public base URL in the application. Rewriting response headers does not repair links in HTML.

Further reading · [httpd.apache.org](https://httpd.apache.org/docs/2.4/mod/mod_proxy.html)

Related guide · [Why the upstream sees an internal Host after NGINX forwarding](/en/p/nginx-proxy-pass-host-header-preservation/)
