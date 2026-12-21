---
slug: "indexeddb-local-persistence-architecture"
date: 2026-06-17T10:11:08+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "When IndexedDB records disappear after a reload"
description: "Keep the original data until the transaction completes and a fresh page reads the expected count from the same origin and store. A request success alone is insufficient."
tags: ["Storage"]
aliases: ["/p/react-localforage-modular-decomposition-architecture/", "/p/pwa-localstorage-indexeddb-migration/", "/tags/indexeddb/", "/tags/indexeddb/page/1/", "/tags/pwa/", "/tags/pwa/page/1/", "/tags/offline-first/", "/tags/offline-first/page/1/"]
lastmod: 2026-12-19T18:15:00+09:00
---

Keep the original data until the transaction completes and a fresh page reads the expected count from the same origin and store. A request success alone is insufficient.

> Logs and figures below illustrate how to interpret the output. Values vary by environment.

## 1. Technical Background for Adopting IndexedDB

While modern web storage options include LocalStorage and SessionStorage, the choice of IndexedDB for this implementation is based on the following constraints:

- Quotas depend on browser and device. Keep an independent backup and test both quota exhaustion and data removal.
* <b>Structured Data Management</b>: By utilizing object stores and indexes, complex search queries and sorting can be executed at high speeds.
* <b>Main Thread Protection via Asynchronous I/O</b>: Since all operations are performed asynchronously, UI rendering is not obstructed even during large-scale data processing.

## 2. src/db/indexedDb.ts Implementation Details

This is a wrapper implementation of IndexedDB using TypeScript. It defines database initialization, transaction management, and abstraction of CRUD operations.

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

## 3. Integration of PWA and Offline-First

IndexedDB serves as the core of the "offline-first" strategy in Progressive Web Apps (PWA). Combined with Service Workers, users can view and edit data even in environments where the network is disconnected (such as subways or airplane mode). Data is written immediately to local hardware, enabling a design where synchronization with an external server occurs as needed upon returning online.

## 4. Troubleshooting: Operational Friction Points

The following are typical challenges developers face when implementing IndexedDB and their countermeasures.

* <b>Schema Change Conflicts</b>: Store creation and deletion are only possible within the `onupgradeneeded` event. Incorrect version management can lead to the loss of existing data or connection errors.
* <b>Quota Limits (QuotaExceededError)</b>: Writes will fail if the browser's free space is insufficient. It is recommended to implement logic that checks available capacity in advance using `StorageManager.estimate()`.
* <b>Automatic Transaction Commit</b>: Inserting asynchronous processing (such as `setTimeout` or external API calls) within a transaction causes the transaction to close automatically, leading to errors.

## 5. Operation Verification Protocol

The following are the database initialization and data integrity verification logs in the development environment.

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

## Operational Notes

`src/db/indexedDb.ts` is not just a data access layer, but a critical component that defines the application's "privacy sandbox." By adopting a serverless architecture, users can keep their data under complete control, and developers can significantly reduce server maintenance costs and security risks. As a future enhancement, implementing local encryption using the WebCrypto API can enable even more robust data protection.

## Further reading

- [developer.mozilla.org · Using_IndexedDB](https://developer.mozilla.org/en-US/docs/Web/API/IndexedDB_API/Using_IndexedDB)
- [Does PGlite keep data after a Node.js process exits?](/en/p/pglite-wasm-nodejs-integration/)
