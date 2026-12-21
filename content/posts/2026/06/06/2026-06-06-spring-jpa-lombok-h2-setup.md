---
slug: "spring-jpa-lombok-h2-setup"
date: 2026-06-06T09:50:48+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "Spring Boot と H2 で再起動後にテーブルが消える場合"
description: "接続 URL がメモリ型かファイル型かを確認し、次に JPA のスキーマ初期化を確認します。永続化したファイルでも、起動時に表を再作成すれば以前の行は残りません。"
tags: ["SQL", "Storage", "Spring-Boot", "Database"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/spring-data-jpa/", "/tags/spring-data-jpa/page/1/", "/tags/lombok/", "/tags/lombok/page/1/", "/tags/h2-database/", "/tags/h2-database/page/1/"]
---

アプリの再起動でテーブルが消えるときは、接続したデータベースが違う場合と、同じデータベースでテーブルが作り直された場合を分けます。先に Hibernate を外して、接続先だけで差が出るか確認しました。

## 新しい JVM から同じ URL を開く

OpenJDK 21 と H2 2.3.232 で実行しました。空の検証用ディレクトリにこのバージョンの H2 の JAR を `h2.jar` として置き、Bash で実行します。パスワードなしの `sa` はこのローカルの使い捨て DB 専用です。

読み取り時に `IFEXISTS=TRUE` を付けるのがポイントです。誤った場所に空の DB が自動作成されるのを防ぎます。最初の読み取りは意図的に失敗させ、次の試験へ進みます。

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

| 接続先 | 新しい JVM での結果 | 解釈 |
| --- | --- | --- |
| `mem:lab` | `Database "mem:lab" not found`、90146 | 元の JVM は終了済み |
| `file:…/lab` | `ID` が 7 の1行 | 同じファイルから読めた |

`DB_CLOSE_DELAY=-1` は同じ JVM 内で最後の接続が閉じた後もメモリ DB を残すための設定です。JVM 自体をまたぐ保存先にはなりません。

## ファイルでは成功し、Spring Boot で消える場合

1. 有効なプロファイルと `spring.datasource.url` を確認します。相対パスなら起動ディレクトリも記録します。認証情報を含む URL は共有しません。
2. 開発用コピーで起動と停止の両方の DDL を確認します。`spring.jpa.hibernate.ddl-auto` が `create` や `create-drop` なら、同じファイルでも再作成が起こり得ます。
3. `schema.sql`、マイグレーション、初期データの投入処理も確認します。テーブルがあるのに行だけ消えた場合は、初期化時の削除や別スキーマも調べます。

この試験で確認したのは H2 単体の動作です。既存環境の設定を変える前にバックアップを取り、コピーで起動前後の件数を突き合わせます。

## 参考資料と次の手順

- [H2 · Database URLs](https://www.h2database.com/html/features.html)
- [Spring Boot · Database initialization](https://docs.spring.io/spring-boot/how-to/data-initialization.html)
- [Node.js で PGlite を閉じた後もデータが残るか](/p/pglite-wasm-nodejs-integration/)
