---
slug: "linux-security-orphaned-gid-audit"
date: 2026-06-02T17:02:37+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Linux でグループ名が数字だけになったときの確認順"
description: "移行後にファイルのグループ名が 12345 と表示されても、所有権を変更する前に、保存された番号と名前の解決を分けて調べます。"
tags: ["Linux", "Permissions"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/gid/", "/tags/gid/page/1/"]
---

移行後にファイルのグループ名が 12345 と表示されても、所有権を変更する前に、保存された番号と名前の解決を分けて調べます。

## ファイルを一つ選ぶ

GNU stat の例です。sample は対象ファイル、12345 は最初の出力の番号に置き換えます。最後は現在のプロセスのグループ一覧です。

```bash
stat -c 'gid=%g group=%G path=%n' ./sample
getent group 12345
id -G
```

## 移行元と移行先で比べる

同じ番号が別名になる場合は、アカウント体系が一致していない可能性があります。変更対象を決める前に、両方の管理台帳と照合します。

getent が結果を返さない場合は、名前サービスの一時的な停止やコンテナ内の設定差も候補です。応答がないだけで孤立した番号と決めつけません。

同じ GID を参照する共有ストレージや実行中のサービスがあれば、先に影響範囲を記録します。表示を直すためだけにグループを削除したり番号を再利用したりしません。

参考資料 · [man7.org](https://man7.org/linux/man-pages/man1/getent.1.html)

関連記事 · [chmod と chown のどちらを調べるか。所有者と権限の読み方](/p/linux-posix-permission-chown-chmod-management/)
