---
slug: "api-gateway-cognito-jwt-authorizer"
date: 2026-12-13T10:10:06+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "When a JWT authorizer accepts GET but rejects POST"
description: "A token that can list orders may not authorize order creation. Compare route scopes on an API Gateway HTTP API."
tags: ["API-Gateway", "JWT", "AWS", "Authentication"]
lastmod: 2026-12-19T18:15:00+09:00
---

A token that can list orders may not authorize order creation. Compare route scopes on an API Gateway HTTP API.

## Map the two routes

This example is a design sketch. Inspect the deployed stage and record method, path, authorizer and required scopes for each route.

```text
GET /orders     orders:read
POST /orders    orders:write
```

## Locate the failed check

With only orders:read, successful listing and denied creation are expected. Confirm whether this user should write before changing any policy.

If both fail, check header presence, issuer, intended audience and expiration. Use request IDs for correlation. Keep tokens out of logs and external decoders.

Multiple authorization scopes on one route require at least one match. Enforce an all-scopes requirement separately. Check integration logs to distinguish a downstream denial.

Further reading · [docs.aws.amazon.com](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html)

Related guide · [Missing REST API execution logs in CloudWatch](/en/p/apigateway-cloudwatch-logging-iam-setup/)
