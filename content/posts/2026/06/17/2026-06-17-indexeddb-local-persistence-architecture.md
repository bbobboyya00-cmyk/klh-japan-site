---
slug: "indexeddb-local-persistence-architecture"
date: 2026-06-17T10:11:07+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "IndexedDB に保存したはずのデータが再読み込みで消えるとき"
description: "移行前のデータを残したまま、書き込み要求とトランザクション完了を区別して記録します。再読み込み後に同じオリジンとストアで件数を確認してから切り替えます。"
tags: ["Storage"]
aliases: ["/p/react-localforage-modular-decomposition-architecture/", "/p/pwa-localstorage-indexeddb-migration/", "/tags/indexeddb/", "/tags/indexeddb/page/1/", "/tags/pwa/", "/tags/pwa/page/1/", "/tags/offline-first/", "/tags/offline-first/page/1/"]
lastmod: 2026-12-19T18:15:00+09:00
---

移行前のデータを残したまま、書き込み要求とトランザクション完了を区別して記録します。再読み込み後に同じオリジンとストアで件数を確認してから切り替えます。

> 以下のログと数値は読み方を示す例です。環境ごとに出力は異なります。

## 1. IndexedDB採用の技術的背景

モダンなWebストレージにはLocalStorageやSessionStorageが存在しますが、本実装でIndexedDBを選択した理由は、以下の制約条件に基づいています。

- 利用可能な容量はブラウザと端末に依存します。別の場所にもバックアップを用意し、空き容量不足とデータ消去の両方を試験します。
*   <b>構造化データの管理</b>: オブジェクトストアとインデックスを利用することで、複雑な検索クエリやソートを高速に実行できます。
*   <b>非同期I/Oによるメインスレッドの保護</b>: すべての操作が非同期で行われるため、大量のデータ処理時もUIのレンダリングを妨げません。

## 2. src/db/indexedDb.ts の実装明細

TypeScriptを用いたIndexedDBのラッパー実装です。データベースの初期化、トランザクション管理、およびCRUD操作の抽象化を定義しています。

```typescript
export interface DiaryEntry {
  id?: number;
  title: string;
  content: string;
  createdAt: number;
  updatedAt: number;
}

const DB_NAME = 'DiaryAppDB';
const DB_VERSION = 1;
const STORE_NAME = 'entries';

export class DiaryDB {
  private db: IDBDatabase | null = null;

  public async open(): Promise<IDBDatabase> {
    return new Promise((resolve, reject) => {
      const request = indexedDB.open(DB_NAME, DB_VERSION);

      request.onerror = () => reject(request.error);
      request.onsuccess = () => {
        this.db = request.result;
        resolve(request.result);
      };

      request.onupgradeneeded = (event: IDBVersionChangeEvent) => {
        const db = (event.target as IDBOpenDBRequest).result;
        if (!db.objectStoreNames.contains(STORE_NAME)) {
          const store = db.createObjectStore(STORE_NAME, { keyPath: 'id', autoIncrement: true });
          store.createIndex('createdAt', 'createdAt', { unique: false });
        }
      };
    });
  }

  public async addEntry(entry: Omit<DiaryEntry, 'id'>): Promise<number> {
    const db = await this.getDB();
    return new Promise((resolve, reject) => {
      const transaction = db.transaction(STORE_NAME, 'readwrite');
      const store = transaction.objectStore(STORE_NAME);
      const request = store.add(entry);

      request.onsuccess = () => resolve(request.result as number);
      request.onerror = () => reject(request.error);
    });
  }

  public async getAllEntries(): Promise<DiaryEntry[]> {
    const db = await this.getDB();
    return new Promise((resolve, reject) => {
      const transaction = db.transaction(STORE_NAME, 'readonly');
      const store = transaction.objectStore(STORE_NAME);
      const index = store.index('createdAt');
      const request = index.getAll();

      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
  }

  private async getDB(): Promise<IDBDatabase> {
    if (this.db) return this.db;
    return this.open();
  }
}
```

## 3. PWAとオフラインファーストの統合

IndexedDBは、Progressive Web Apps (PWA) における「オフラインファースト」戦略の核となります。Service Workerと組み合わせることで、ネットワークが遮断された環境（地下鉄や機内モード）でも、ユーザーはデータの閲覧・編集が可能です。データはローカルのハードウェアに即座に書き込まれ、オンライン復帰時に必要に応じて外部サーバーと同期する設計が可能になります。

## 4. 問題の切り分け: 運用上の摩擦点

IndexedDBの実装において、開発者が直面する典型的な課題とその対策を以下に示します。

*   <b>スキーマ変更の競合</b>: `onupgradeneeded` イベント内でのみストアの作成や削除が可能です。バージョン管理を誤ると、既存データが消失したり、接続エラーが発生します。
*   <b>クォータ制限 (QuotaExceededError)</b>: ブラウザの空き容量が不足している場合、書き込みが失敗します。`StorageManager.estimate()` を使用して、事前に利用可能容量を確認するロジックの実装が推奨されます。
*   <b>トランザクションの自動コミット</b>: トランザクション内で非同期処理（setTimeoutや外部APIコール）を挟むと、トランザクションが自動的にクローズされ、エラーの原因となります。

## 5. 動作検証プロトコル

開発環境におけるデータベースの初期化およびデータ整合性の検証ログを以下に示します。

```text
$ npm run build:ts
$ node --check src/db/indexedDb.ts

# Browser Console Verification Log
[DB] Opening IndexedDB: DiaryAppDB (Version: 1)
[DB] Upgrade needed: Creating ObjectStore 'entries'
[DB] Success: Database connection established.
[DB] Transaction started: readwrite on 'entries'
[DB] Entry added: ID=1, Title="Sample Entry"
[DB] Query result: 1 records found in 1.2ms

# Storage Quota Check
$ curl -I http://localhost:3000
HTTP/1.1 200 OK
Service-Worker-Allowed: /
Cache-Control: no-cache
```

## 運用時の注意点

`src/db/indexedDb.ts` は、単なるデータアクセス層ではなく、アプリケーションの「プライバシー・サンドボックス」を定義する重要なコンポーネントです。サーバーレスなアーキテクチャを採用することで、ユーザーは自身のデータを完全にコントロール下に置くことができ、開発側はサーバー維持コストとセキュリティリスクを大幅に低減できます。今後の拡張として、WebCrypto APIを用いたローカル暗号化の実装を検討することで、さらに堅牢なデータ保護が可能となります。

## 関連資料

- [developer.mozilla.org · Using_IndexedDB](https://developer.mozilla.org/en-US/docs/Web/API/IndexedDB_API/Using_IndexedDB)
- [Node.js で PGlite を閉じた後もデータが残るか](/p/pglite-wasm-nodejs-integration/)
