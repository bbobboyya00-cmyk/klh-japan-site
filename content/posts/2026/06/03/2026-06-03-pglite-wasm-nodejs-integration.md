---
slug: "pglite-wasm-nodejs-integration"
date: 2026-06-01T08:12:26+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "Node.js で PGlite を閉じた後もデータが残るか"
description: "同じプロセス内の読み書きに加えて、終了後に同じ保存先を開き直します。永続化を試す場合はメモリ上の DB とディレクトリ指定の DB を区別してください。"
tags: ["PostgreSQL", "SQL", "Storage", "Node.js", "Database"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/pglite/", "/tags/pglite/page/1/", "/tags/wasm/", "/tags/wasm/page/1/"]
---

`INSERT` の直後に同じ接続で値が読めても、プロセス終了後の保存は確認できません。そこで同じスクリプトを「書く側」と「読む側」に分け、別々の Node.js プロセスで実行しました。

## 読む側でテーブルを作らない

空の作業用ディレクトリに `probe.mjs` として保存します。読む側でも `CREATE TABLE IF NOT EXISTS` を実行すると、「テーブルがない」と「テーブルはあるが行がない」の区別が消えます。ここでは `to_regclass` で存在を先に確かめます。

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

## 保存先だけを変えて4回起動する

Node.js 24.24.0 と PGlite 0.3.14 を使いました。以下は Bash 用です。毎回新しいディレクトリを用意し、既存のデータベースは指定しません。

```bash
npm install --save-exact @electric-sql/pglite@0.3.14
d=$(mktemp -d) || exit 1
for path in memory:// "$d/store"; do
  node probe.mjs seed "$path"
  node probe.mjs read "$path"
done
```

上から順にメモリの書き込みと再読込、ディレクトリの書き込みと再読込です。

```text
[ { id: 7 } ]
no table
[ { id: 7 } ]
[ { id: 7 } ]
```

## 2行目と4行目から分かること

メモリでは次のプロセスにテーブルがありません。ディレクトリを共有した場合は、テーブルも行も残りました。`[]` ならテーブルは存在し、検索結果が空という意味です。

ファイル保存を選んだのに2行目と同じ結果なら、起動元が解決した絶対パスを両方で比較します。サービスの作業ディレクトリが違うと、同じ相対パスでも別のストアを初期化できます。コンテナではマウント先も照合します。

この実験では `close()` を待ってから次を起動しました。異常終了からの復旧、同時書き込み、ブラウザーのストレージは対象外です。

## 参考資料と次の手順

- [PGlite · File systems](https://pglite.dev/docs/filesystems)
- [PGlite · API](https://pglite.dev/docs/api)
- [IndexedDB に保存したはずのデータが再読み込みで消えるとき](/p/indexeddb-local-persistence-architecture/)
- [Spring Boot と H2 で再起動後にテーブルが消える場合](/p/spring-jpa-lombok-h2-setup/)
