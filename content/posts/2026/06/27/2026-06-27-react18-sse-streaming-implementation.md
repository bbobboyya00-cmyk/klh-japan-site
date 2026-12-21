---
slug: "react18-sse-streaming-implementation"
date: 2026-06-27T10:48:23+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "React の画面を開き直すと SSE の受信が重なる場合"
description: "同じ通知が二度表示されたら、サーバーから二度送られたのか、古い画面の接続が残ったのかを区別します。"
tags: ["React", "HTTP", "Streaming"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/sse/", "/tags/sse/page/1/"]
---

同じ通知が二度表示されたら、サーバーから二度送られたのか、古い画面の接続が残ったのかを区別します。

## 接続の寿命を画面に合わせる

ブラウザ側の React で通常の message イベントを受けるフックです。最後の値だけを保存します。履歴を全件保存する用途には向きません。

```javascript
import { useEffect, useState } from 'react';

export function useLastEvent(url) {
  const [last, setLast] = useState(null);
  useEffect(() => {
    setLast(null);
    const source = new EventSource(url);
    source.onmessage = event => setLast(event.data);
    return () => source.close();
  }, [url]);
  return last;
}
```

## 接続とイベントを別々に数える

開発者ツールで画面を開き、別画面に移動して戻ります。終了済みの行を除き、同じ URL に対して受信中の接続がいくつあるかを確認します。

複数残るなら、同じフックを別コンポーネントでも呼んでいないか確認します。開発時の再実行でも、前の接続が閉じられることが重要です。

接続が一つなら、再接続前後のイベント ID を照合します。イベント名を指定して送るサーバーでは、その名前のリスナーも必要です。

参考資料 · [developer.mozilla.org](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)

関連記事 · [Python の WSGI と ASGI を接続の寿命から比べる](/p/python-web-interface-cgi-wsgi-asgi/)
