---
title: "One MCP tool is missing: check the next page of tools/list"
slug: "mcp-agent-architecture-operational-notes"
date: 2026-10-19T10:10:19+09:00
draft: false
image: ""
description: "Trace an incomplete tool list with a two-page Python fixture and a repeated-cursor test."
categories: ["Backend Architecture"]
tags: ["HTTP", "JSON"]
author: "K-Life Hack"
lastmod: 2026-12-19T17:55:00+09:00
aliases: ["/tags/mcp/", "/tags/mcp/page/1/", "/tags/pagination/", "/tags/pagination/page/1/"]
---

Suppose lookup appears in a client but report never does. Compare what the client received with what the interface displayed. No tool execution is necessary.

## Follow the response

For MCP 2025-06-18, pass result.nextCursor back unchanged as params.cursor on the next tools/list request when present. This Python 3 fixture represents only the result objects and makes no network requests.

```python
import json
pages = {
    None: {"tools": [{"name": "lookup"}], "nextCursor": "p2"},
    "p2": {"tools": [{"name": "report"}]}
}
cursor, seen, names = None, set(), []
while True:
    if cursor in seen:
        raise ValueError("repeated cursor")
    seen.add(cursor)
    result = pages[cursor]
    names.extend(t["name"] for t in result["tools"])
    cursor = result.get("nextCursor")
    if cursor is None:
        break
print(json.dumps(names))
```

```text
["lookup", "report"]
```

Reading the first page alone yields just lookup. Add "nextCursor": "p2" to the second result to exercise the repeated-cursor guard. A real client also needs a page limit and deadline in case each successive cursor is unique.

## Three observations that narrow the fault

- A continuation exists but only one request was sent. Inspect the pagination loop.
- The response contains report. Check interface filters and cache refresh.
- The entire list lacks report. Verify the server identity and the permissions of the connected account.

For this investigation, record the page number, item count and whether another page exists. Omit the cursor value and tool arguments from logs.

## References

- [MCP · Tools (2025-06-18)](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)
