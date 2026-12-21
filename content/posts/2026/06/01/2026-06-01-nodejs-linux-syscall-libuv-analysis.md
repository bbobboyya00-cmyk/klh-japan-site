---
slug: "nodejs-linux-syscall-libuv-analysis"
date: 2026-05-25T10:03:53+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "Node.js の write が false を返すとき、同じデータを送り直すべきか"
description: "低速な出力先へ書き込むとき、false を失敗と解釈して同じデータを再送すると、重複することがあります。"
tags: ["Node.js", "Streaming"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/streams/", "/tags/streams/page/1/"]
---

低速な出力先へ書き込むとき、false を失敗と解釈して同じデータを再送すると、重複することがあります。

## 4 バイトの書き込みで試す

Node.js の CommonJS ファイルとして保存します。出力先をメモリ上に作り、完了通知を次の処理まで遅らせます。

```javascript
const { Writable } = require('node:stream');
const out = new Writable({
  highWaterMark: 4,
  write(chunk, encoding, done) { setImmediate(done); }
});
out.once('drain', () => {
  console.log('drain');
  out.end();
});
console.log('accepted without waiting:', out.write('abcd'));
```

## 次のチャンクを待たせる

この例は最初に false、その後に drain と表示します。最初のデータはすでに渡されているため、同じチャンクを再送しません。

実際の処理では次の書き込みを待たせます。drain は相手のアプリが保存を終えた通知ではありません。必要ならアプリ側で確認応答を定義します。

途中の切断やエラーがあれば待ち続けないようにします。ファイル転送なら pipeline を使って終了と例外を一緒に扱う方法もあります。

参考資料 · [nodejs.org](https://nodejs.org/api/stream.html)

関連記事 · [React の画面を開き直すと SSE の受信が重なる場合](/p/react18-sse-streaming-implementation/)
