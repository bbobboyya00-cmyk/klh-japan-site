---
title: "Spring Boot と React の JWT 移行で、401 の直後に更新が重なるとき"
slug: "spring-boot-react-jwt-migration-guide"
date: 2026-06-10T18:54:11+09:00
draft: false
image: ""
description: "同時に失敗した 3 件のリクエストを使い、更新処理が失敗した後に再び呼び出せるかを調べます。"
categories: ["Backend Architecture"]
tags: ["JWT", "React", "Spring-Boot", "Authentication"]
author: "K-Life Hack"
lastmod: 2026-12-19T17:55:00+09:00
aliases: ["/tags/spring-security/", "/tags/spring-security/page/1/"]
---

画面を開くとプロフィール、通知、設定の取得が同時に始まるとします。3 件が続けて 401 を返したとき、開発者ツールで最初に数えたいのは更新用の通信です。

## 401 を見てすぐに更新しない

Spring Security 側で想定する発行者と接続先の環境が一致しているかを先に確認します。別環境のトークンを使っている場合、同じ発行者に再発行を頼んでも解決しません。ログにトークン本体は残さず、サーバーの判定理由とリクエスト ID を照合します。

## 失敗した Promise を次の操作に持ち越さない

以下は Node.js で試せる模擬処理です。更新中の Promise を共有し、成功時も失敗時も finally で参照を外します。認証サーバーには接続しません。

```javascript
let pending;
let calls = 0;
function refreshOnce(refresh) {
  if (!pending) {
    pending = Promise.resolve().then(refresh)
      .finally(() => { pending = undefined; });
  }
  return pending;
}
async function demo() {
  const fail = () => { calls++; throw Error("expired"); };
  const group = await Promise.allSettled(
    [1, 2, 3].map(() => refreshOnce(fail))
  );
  console.log(calls, group.map(x => x.status).join(","));
  await refreshOnce(() => { calls++; });
  console.log(calls);
}
demo().catch(console.error);
```

```text
1 rejected,rejected,rejected
2
```

1 行目の 1 は更新関数の呼び出し回数です。待っていた 3 件はすべて失敗します。2 行目が 2 なら、次の独立した操作では新しい処理が始まっています。finally の行を外すと、失敗済みの Promise が再利用されて 2 行目には到達しません。

## アプリに組み込む前の確認

更新要求そのものは再試行の対象から外します。更新に失敗した場合は再ログインを案内し、成功した場合も元の要求の再送は最大 1 回に制限します。注文などの書き込みは、重複防止の仕組みを確認するまで自動再送しません。この例が共有する範囲は同じ JavaScript 実行環境だけです。別タブや別利用者のセッションには使い回せません。

## 参考資料

- [Spring Security · JWT Resource Server](https://docs.spring.io/spring-security/reference/servlet/oauth2/resource-server/jwt.html)
