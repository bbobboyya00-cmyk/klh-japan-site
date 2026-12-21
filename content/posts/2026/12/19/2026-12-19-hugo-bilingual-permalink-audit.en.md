---
title: "Checking for missing Hugo translations with Python"
slug: "hugo-bilingual-permalink-audit"
date: "2026-12-19T07:32:00+09:00"
lastmod: 2026-12-21T15:00:00+09:00
draft: false
image: ""
description: "Compare two language indexes, then check the planned list for posts missing in both languages."
categories: ["DevOps Logistics"]
tags: ["Python", "Git", "JSON"]
author: "K-Life Hack"
aliases: ["/tags/hugo/", "/tags/hugo/page/1/", "/tags/i18n/", "/tags/i18n/page/1/"]
---

A count difference of two does not prove that two translations are missing. If one article exists only in English, three must exist only in Japanese. Before editing K-Life Hack on December 19, 2026, we compared the two sets of URLs.

## Pick a stable key

This site uses `/p/slug/` for Japanese and `/en/p/slug/` for English. Both search indexes also include standalone pages. The script filters those out and compares the part of each path that stays the same across languages.

Run this from the repository root. The code ran under Python 3.12.16, reads two local files and makes no network requests.

```python
import json
from pathlib import Path

def slugs(path, prefix):
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    keys = [r["permalink"][len(prefix):].rstrip("/")
            for r in rows if r["permalink"].startswith(prefix)]
    if len(keys) != len(set(keys)):
        raise ValueError(f"duplicate permalink in {path}")
    return set(keys)

ja = slugs("docs/index.json", "/p/")
en = slugs("docs/en/index.json", "/en/p/")
if not ja or not en:
    raise SystemExit("Check the index files and URL prefixes")
print("ja", len(ja), "en", len(en), "pairs", len(ja & en))
print("ja only", sorted(ja - en))
print("en only", sorted(en - ja))
```

```text
ja 157 en 155 pairs 155
ja only ['k6-prometheus-grafana-load-testing', 'linux-firewall-management-systems-analysis']
en only []
```

This is the output before the cleanup. Every English post had a Japanese counterpart. The two exceptions on the Japanese side called for different decisions.

| Japanese-only entry | Finding | Decision |
| --- | --- | --- |
| k6 load test | Its success rule included 4xx responses, obscuring whether the intended request worked | Withdraw the test |
| Linux firewall tools | A second article covered the same four tools | Consolidate into the [comparison](/en/p/linux-firewall-management-implementation-note/) |

## Adapt the check to another project

The [Japanese index](/index.json) and [English index](/en/index.json) are custom outputs. If your build uses `public`, change both paths. Inspect the first record to see whether the permalink is a path or an absolute URL. The script stops if either prefix matches nothing.

For translated slugs, export a common translation ID and compare that instead. A matching key tells you that a page exists. It cannot detect untranslated paragraphs, which we checked separately in the English text.

## What to expect on the next build

Publishing one bilingual post increases both language counts and the intersection by one. If only one count moves, check publish dates, draft flags and language suffixes. Redirect pages are outside these indexes, so test their destinations independently.

## Repeat the test after the editorial review

On December 21, 2026 we checked the public indexes against the repository at `f9a8c1a`. Running the same script gave this result.

```text
ja 95 en 95 pairs 95
ja only []
en only []
```

Each index had 99 entries. Excluding About, Archives, Disclaimer and Privacy left 95 articles per language. No translation was missing by path. A simultaneous omission from both languages would pass the pair check, so we also compared the retained URLs from the previous review with both public indexes. The sets matched.
