---
slug: "react18-sse-streaming-implementation"
date: 2026-06-27T10:48:24+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "Repeated SSE messages after reopening a React screen"
description: "A repeated notification can come from two deliveries on one connection or a subscription left behind by a previous screen."
tags: ["React", "HTTP", "Streaming"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/sse/", "/tags/sse/page/1/"]
---

A repeated notification can come from two deliveries on one connection or a subscription left behind by a previous screen.

## Tie each connection to an effect

This browser-side React hook listens for ordinary message events and retains only the latest value. It is not an event archive.

```javascript
import { useEffect, useState } from 'react';

export function useLastEvent(url) {
  const [last, setLast] = useState(null);
  useEffect(() => {
    setLast(null);
    const source = new EventSource(url);
    source.onmessage = event => setLast(event.data);
    return () => source.close();
  }, [url]);
  return last;
}
```

## Count streams and events separately

Open the screen, navigate away and return. Count active streams for the same URL in developer tools, excluding closed rows.

If several remain, look for multiple mounted consumers. During development effect replay, the previous connection should close.

With a single stream, compare event IDs across reconnects. Named events require listeners registered for those names.

Further reading · [developer.mozilla.org](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)

Related guide · [Compare WSGI and ASGI by connection lifetime](/en/p/python-web-interface-cgi-wsgi-asgi/)
