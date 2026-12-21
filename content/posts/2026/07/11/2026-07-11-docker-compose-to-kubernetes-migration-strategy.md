---
slug: "docker-compose-to-kubernetes-migration-strategy"
date: 2026-07-11T10:06:06+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Compose から Kubernetes へ移す前に、DB 停止時の挙動を決める"
description: "DB の一時停止で全 Pod が同時に再起動すると、復旧時に接続が集中します。移行時に二つの判定を分けて設計します。"
tags: ["Docker", "Docker-Compose", "Kubernetes"]
lastmod: 2026-12-19T18:15:00+09:00
---

DB の一時停止で全 Pod が同時に再起動すると、復旧時に接続が集中します。移行時に二つの判定を分けて設計します。

## 4 通りの状態を列挙する

すべての要求に DB が必要で、接続は自動回復するアプリを想定します。Python で判定表を作る例です。

```python
import itertools
for process_ok, db_ok in itertools.product([True, False], repeat=2):
    print(process_ok, db_ok, "ready", process_ok and db_ok,
          "live", process_ok)
```

```text
True True ready True live True
True False ready False live True
False True ready False live False
False False ready False live False
```

## 2 行目に注目する

アプリが正常で DB だけが停止した行では、ready は False、live は True です。新規の通常トラフィックを外し、プロセスは残す想定です。

検証環境で依存先の応答を模擬し、Ready の変化と再起動回数を別々に記録します。復旧後に再接続して Ready に戻ることまで確認します。

キャッシュだけで処理できる要求があるなら、この表ではサービスを止めすぎます。起動時だけ遅い場合は startup probe も別に検討します。

参考資料 · [kubernetes.io](https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/)

関連記事 · [PostgreSQL が running でもアプリの初回接続が失敗する理由](/p/docker-compose-postgres-healthcheck-readiness/)
