---
slug: "fastapi-architecture-implementation-deep-dive"
date: 2026-05-28T10:04:17+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "Finding the rejected input in a FastAPI 422 response"
description: "Change a single type in a test request. Compare whether the error location points to a path parameter, query or body. Strip actual input and personal data from shared examples."
tags: ["Python", "HTTP", "JSON"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/fastapi/", "/tags/fastapi/page/1/"]
---

The control request sends `{"units": 2}` to `POST /orders/7?size=1` and returns a total of 2. An invalid order number, size or unit count can each produce 422. A form needs to know which input to highlight.

## Change one input at a time

Save this as `probe.py`. The example uses FastAPI’s default request validation. TestClient calls the app directly, so there is no listening socket.

```python
from typing import Annotated
from fastapi import FastAPI, Query
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

class Line(BaseModel):
    units: int = Field(ge=1)

app = FastAPI()

@app.post("/orders/{item}")
def order(item: int, line: Line, size: Annotated[int, Query(ge=1)]):
    return {"total": size * line.units}

with TestClient(app) as client:
    for item, size, units in [(7, 1, 2), ("x", 1, 2), (7, 0, 2),
                              (7, 1, 0), ("x", 0, 0)]:
        res = client.post(f"/orders/{item}", params={"size": size},
                          json={"units": units})
        fields = sorted(".".join(map(str, e["loc"]))
                        for e in res.json().get("detail", []))
        print(res.status_code, fields)
```

The run used Python 3.12.16. Start in a clean directory.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install fastapi==0.115.12 pydantic==2.11.5 httpx==0.28.1
.venv/bin/python probe.py
```

## Compare the five responses

For comparison the script extracts just the location of each error from `detail` and sorts the locations.

```text
200 []
422 ['path.item']
422 ['query.size']
422 ['body.units']
422 ['body.units', 'path.item', 'query.size']
```

- `path.item` points to the order number in the URL. The string `x` cannot be parsed as an integer.
- `query.size` points to `?size=0`. Editing the JSON leaves this value unchanged.
- `body.units` points to the field inside the JSON. The lower bound `ge=1` accepts 1 and rejects 0.

In the last case a form that reads only `detail[0]` may send its user through several correction cycles. Map each location to its field before asking for a resubmission.

## What if the error has another shape?

A custom exception handler or an upstream gateway may produce a different response. Run the app-only control first and add each intermediary back in turn. In production diagnostics, retain only known field names and counts. Avoid recording the submitted values or authorization headers.

## References and next steps

- [FastAPI · Testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [FastAPI · Handling errors](https://fastapi.tiangolo.com/tutorial/handling-errors/)
- [Compare WSGI and ASGI by connection lifetime](/en/p/python-web-interface-cgi-wsgi-asgi/)
