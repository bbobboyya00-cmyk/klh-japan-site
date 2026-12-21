---
slug: "nodejs-linux-syscall-libuv-analysis"
date: 2026-05-25T10:03:53+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "Node.js write returned false. Should you send the same data again?"
description: "When a slow destination applies backpressure, treating false as a failed write can duplicate the chunk."
tags: ["Node.js", "Streaming"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/streams/", "/tags/streams/page/1/"]
---

When a slow destination applies backpressure, treating false as a failed write can duplicate the chunk.

## Try one four-byte write

Save this as a CommonJS file. The in-memory destination delays its callback with setImmediate.

```javascript
const { Writable } = require('node:stream');
const out = new Writable({
  highWaterMark: 4,
  write(chunk, encoding, done) { setImmediate(done); }
});
out.once('drain', () => {
  console.log('drain');
  out.end();
});
console.log('accepted without waiting:', out.write('abcd'));
```

## Pause the next chunk

The example prints false followed by drain. The first chunk has already been passed to the stream. Do not submit it again.

Wait before producing more writes. A drain event does not confirm remote application persistence. Define a separate acknowledgement if needed.

Handle errors and closure so the producer cannot wait forever. For file transfers, consider pipeline to coordinate completion and failure.

Further reading · [nodejs.org](https://nodejs.org/api/stream.html)

Related guide · [Repeated SSE messages after reopening a React screen](/en/p/react18-sse-streaming-implementation/)
