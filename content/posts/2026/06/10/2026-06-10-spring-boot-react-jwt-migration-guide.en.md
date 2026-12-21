---
title: "Spring Boot and React JWT migration: three 401s, one refresh"
slug: "spring-boot-react-jwt-migration-guide"
date: 2026-06-10T18:54:12+09:00
draft: false
image: ""
description: "Test whether simultaneous requests share a failed refresh and whether the next operation can start a new one."
categories: ["Backend Architecture"]
tags: ["JWT", "React", "Spring-Boot", "Authentication"]
author: "K-Life Hack"
lastmod: 2026-12-19T17:55:00+09:00
aliases: ["/tags/spring-security/", "/tags/spring-security/page/1/"]
---

A page loads the profile, notifications and preferences concurrently. All three return 401. Count refresh requests in the network panel before adjusting retry settings.

## Check the reason for rejection

Compare the issuer expected by Spring Security with the environment used by the client. Refreshing against the same wrong issuer will not correct a mismatch. Correlate the rejection reason with a request ID and keep tokens out of logs.

## Release a rejected promise

This Node.js simulation shares the in-flight promise and clears it in finally on either outcome. It contacts no authentication server.

```javascript
let pending;
let calls = 0;
function refreshOnce(refresh) {
  if (!pending) {
    pending = Promise.resolve().then(refresh)
      .finally(() => { pending = undefined; });
  }
  return pending;
}
async function demo() {
  const fail = () => { calls++; throw Error("expired"); };
  const group = await Promise.allSettled(
    [1, 2, 3].map(() => refreshOnce(fail))
  );
  console.log(calls, group.map(x => x.status).join(","));
  await refreshOnce(() => { calls++; });
  console.log(calls);
}
demo().catch(console.error);
```

```text
1 rejected,rejected,rejected
2
```

The initial 1 counts refresh calls. All three callers see rejection. The final 2 means a later operation started fresh. Remove the finally line to reproduce a stuck client. The next call reuses the rejected promise and never prints 2.

## Bound the retry path

Exclude refresh requests from interception. On refresh failure, return to sign-in. On success, retry an eligible original request at most once. Do not replay writes such as orders without duplicate protection. This example covers one JavaScript context and a single session. It does not coordinate browser tabs or isolate users on a shared server.

## References

- [Spring Security · JWT Resource Server](https://docs.spring.io/spring-security/reference/servlet/oauth2/resource-server/jwt.html)
