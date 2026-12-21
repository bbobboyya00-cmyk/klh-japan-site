---
slug: "galera-cluster-three-node-expansion"
date: 2026-06-29T11:53:21+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "When to return a third Galera node to the connection pool"
description: "Accepting a SQL connection does not establish that a new member has completed its state transfer. Compare all three members independently."
tags: ["SQL", "Database"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/mariadb/", "/tags/mariadb/page/1/", "/tags/galera/", "/tags/galera/page/1/"]
---

Accepting a SQL connection does not establish that a new member has completed its state transfer. Compare all three members independently.

## Avoid sampling one member three times

Connect directly to each node with an account allowed to read status. Record the endpoint and timestamp alongside each result.

```sql
SHOW GLOBAL STATUS WHERE Variable_name IN (
  'wsrep_cluster_status', 'wsrep_cluster_size',
  'wsrep_cluster_state_uuid', 'wsrep_local_state_comment',
  'wsrep_connected', 'wsrep_ready'
);
```

## Read the results as a group

If the original pair reports Primary with size 2 and the newcomer reports Joining, keep it out of rotation. Inspect the transfer logs for progress.

Look for Primary, size 3 and a matching cluster state UUID across the group. Once the newcomer is Synced, connected and ready, test a representative application read.

Repeat the snapshot if membership is changing. A Non-Primary result alone is insufficient grounds for reinitializing storage or bootstrapping a cluster. Document the last consistent membership and consult the recovery plan.

Further reading · [mariadb.com](https://mariadb.com/docs/maxscale/reference/maxscale-monitors/galera-monitor)

Related guide · [Reviewing a PostgreSQL dump before a Keycloak recovery drill](/en/p/keycloak-postgres-backup-dr-automation/)
