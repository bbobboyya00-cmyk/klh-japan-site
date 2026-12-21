---
slug: "pglite-wasm-nodejs-integration"
date: 2026-06-01T08:12:26+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "Does PGlite keep data after a Node.js process exits?"
description: "Reopen the same storage location in a fresh process. Distinguish a memory database from a directory-backed instance before treating a successful query as a persistence test."
tags: ["PostgreSQL", "SQL", "Storage", "Node.js", "Database"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/en_translation/", "/tags/en_translation/page/1/"]
---

A query immediately after an insert proves that the current connection can see the row. To check persistence, start a second Node.js process that has no code path to create the table in read mode.

## Make a missing table observable

Save this as `probe.mjs` in an empty test directory. A common test mistake is to run `CREATE TABLE IF NOT EXISTS` on both starts. That turns a missing table into an empty table. Here `to_regclass` tells those cases apart before the select.

```javascript
import { PGlite } from '@electric-sql/pglite'
const [mode, path] = process.argv.slice(2)
if (!['seed', 'read'].includes(mode) || !path) throw Error('seed|read path')
const db = new PGlite(path)
try {
  if (mode === 'seed') {
    await db.exec("CREATE TABLE probe(id INT PRIMARY KEY); INSERT INTO probe VALUES (7)")
  }
  const q = await db.query("SELECT to_regclass('public.probe') IS NOT NULL AS found")
  console.log(q.rows[0].found
    ? (await db.query('SELECT id FROM public.probe')).rows
    : 'no table')
} finally {
  await db.close()
}
```

## Change only the storage argument

This run used Node.js 24.24.0 and PGlite 0.3.14. Run these commands in Bash with a new directory each time. Never point the seed command at an existing database.

```bash
npm install --save-exact @electric-sql/pglite@0.3.14
d=$(mktemp -d) || exit 1
for path in memory:// "$d/store"; do
  node probe.mjs seed "$path"
  node probe.mjs read "$path"
done
```

The first two lines are the memory writer and reader. The last two use a shared directory.

```text
[ { id: 7 } ]
no table
[ { id: 7 } ]
[ { id: 7 } ]
```

## Interpret the second and fourth lines

Memory lost the table between processes. The directory retained both the table and the row. An empty array would mean that the table exists but the query found no rows.

If the disk reader also reports `no table`, compare the absolute paths resolved by both launches. A service and a terminal can resolve the same relative path to different directories. For a container, check the mount destination as well.

Each writer waited for `close()` before the reader started. Crash recovery, concurrent writers and browser storage need separate tests.

## References and next steps

- [PGlite · File systems](https://pglite.dev/docs/filesystems)
- [PGlite · API](https://pglite.dev/docs/api)
- [When IndexedDB records disappear after a reload](/en/p/indexeddb-local-persistence-architecture/)
- [Why an H2 table disappears after a Spring Boot restart](/en/p/spring-jpa-lombok-h2-setup/)
