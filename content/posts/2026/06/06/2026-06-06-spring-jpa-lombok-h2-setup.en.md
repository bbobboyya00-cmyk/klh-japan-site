---
slug: "spring-jpa-lombok-h2-setup"
date: 2026-06-06T09:50:49+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "Why an H2 table disappears after a Spring Boot restart"
description: "Inspect the JDBC URL and then the JPA initialization policy. A file-backed database can still lose rows when startup recreates its tables. Test only on disposable data."
tags: ["SQL", "Storage", "Spring-Boot", "Database"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/spring-data-jpa/", "/tags/spring-data-jpa/page/1/", "/tags/lombok/", "/tags/lombok/page/1/", "/tags/h2-database/", "/tags/h2-database/page/1/"]
---

When a table vanishes after a restart, two explanations call for different fixes. The app may have opened another database, or it may have rebuilt the schema in the original one. First remove Hibernate from the experiment.

## Reopen the URL in another JVM

This test used OpenJDK 21 and H2 2.3.232. Put that H2 JAR in an empty test directory as `h2.jar` and run the following in Bash. The blank password for `sa` is only for these disposable local databases.

The reader adds `IFEXISTS=TRUE` so a typo cannot silently create a fresh database. The first read is expected to fail. The script reports that failure and continues to the file test.

```bash
set -eu
d=$(mktemp -d)
probe() {
  java -cp ./h2.jar org.h2.tools.Shell -url "$1" -user sa -password '' -sql "$2"
}
for url in 'jdbc:h2:mem:lab' "jdbc:h2:file:$d/lab"; do
  probe "$url" 'CREATE TABLE sample(id INT PRIMARY KEY); INSERT INTO sample VALUES(7);'
  if ! probe "$url;IFEXISTS=TRUE" 'SELECT id FROM sample;'; then
    echo "read failed: $url" >&2
  fi
done
```

| URL component | Read from a new JVM | Meaning |
| --- | --- | --- |
| `mem:lab` | `Database "mem:lab" not found`, 90146 | The first JVM has exited |
| `file:…/lab` | One row with ID 7 | The file retained the row |

`DB_CLOSE_DELAY=-1` can keep an in-memory database alive after the last connection closes within a JVM. It cannot preserve memory across JVM exits.

## If the file test passes but Spring Boot loses the table

1. Compare the active profile and effective `spring.datasource.url`. Record the working directory for a relative path. Remove credentials before sharing a URL.
2. On a disposable copy, inspect DDL at startup and shutdown. The `create` and `create-drop` modes of `spring.jpa.hibernate.ddl-auto` can recreate tables even in the same file.
3. Check `schema.sql`, migrations and seed routines. If only rows disappeared, look for deletes during initialization and verify the active schema.

These observations cover H2 alone. Before changing the app configuration, back up the database and compare row counts across restarts on a copy.

## References and next steps

- [H2 · Database URLs](https://www.h2database.com/html/features.html)
- [Spring Boot · Database initialization](https://docs.spring.io/spring-boot/how-to/data-initialization.html)
- [Does PGlite keep data after a Node.js process exits?](/en/p/pglite-wasm-nodejs-integration/)
