---
slug: "galera-cluster-three-node-expansion"
date: 2026-06-29T11:53:20+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "Galera に 3 台目を追加した後、いつ接続先に戻すか"
description: "新しいノードで SQL に接続できても、状態転送が終わったとは限りません。3 台とも同じクラスタに参加しているかを別々に確認します。"
tags: ["SQL", "Database"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/mariadb/", "/tags/mariadb/page/1/", "/tags/galera/", "/tags/galera/page/1/"]
---

新しいノードで SQL に接続できても、状態転送が終わったとは限りません。3 台とも同じクラスタに参加しているかを別々に確認します。

## ロードバランサーを経由しない

各ノードに直接接続し、状態を参照できるアカウントで次の SQL を実行します。時刻と接続先も一緒に記録します。

```sql
SHOW GLOBAL STATUS WHERE Variable_name IN (
  'wsrep_cluster_status', 'wsrep_cluster_size',
  'wsrep_cluster_state_uuid', 'wsrep_local_state_comment',
  'wsrep_connected', 'wsrep_ready'
);
```

## 3 台構成の判定例

既存 2 台が Primary で size が 2、新規側が Joining なら、まだ想定の 3 台構成ではありません。新規ノードへの振り分けは保留し、同期の進捗をログで確認します。

全台で Primary、size が 3、同じクラスタ状態 UUID を確認し、追加先が Synced、connected と ready が ON なら、アプリの読み取り確認へ進みます。

値が揺れる場合は時間を置いて再取得します。Non-Primary の表示だけでデータ領域を初期化したりクラスタを再作成したりせず、最後に整合していた構成を記録して復旧手順を確認します。

参考資料 · [mariadb.com](https://mariadb.com/docs/maxscale/reference/maxscale-monitors/galera-monitor)

関連記事 · [Keycloak の復旧訓練で PostgreSQL のダンプをどう点検するか](/p/keycloak-postgres-backup-dr-automation/)
