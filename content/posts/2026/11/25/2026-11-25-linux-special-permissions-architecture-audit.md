---
slug: "linux-special-permissions-architecture-audit"
date: 2026-11-25T10:27:00+09:00
draft: false
aliases: ["/p/linux-special-permissions-setuid-setgid-stickybit/"]
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Linux の権限表示で s と S、t と T はどう違う？"
description: "ディレクトリの表示で大文字の S が見えたとき、まず特殊ビットと検索権限を分けて読みます。実ファイルを変更せずに表示の差を確かめます。"
tags: ["Linux", "Permissions"]
lastmod: 2026-12-19T18:15:00+09:00
---

ディレクトリの表示で大文字の S が見えたとき、まず特殊ビットと検索権限を分けて読みます。実ファイルを変更せずに表示の差を確かめます。

## Python で表示だけを作る

Python 3 の stat にディレクトリ種別を渡します。左端の d はこの指定によるものです。ファイルシステムへの書き込みはありません。

```python
import stat
for mode in (0o0755, 0o2755, 0o2644, 0o1777, 0o1776):
    print(oct(mode), stat.filemode(stat.S_IFDIR | mode))
```

```text
0o755 drwxr-xr-x
0o2755 drwxr-sr-x
0o2644 drw-r-Sr--
0o1777 drwxrwxrwt
0o1776 drwxrwxrwT
```

## どの位置が変わったか

2755 と 2644 ではどちらも setgid が有効です。グループの検索権限がある前者は s、ない後者は S と表示されます。大文字でも特殊ビットは残っています。

1777 と 1776 は最後の 1 ビットだけが違います。その他の利用者の検索権限と sticky bit の組み合わせが t と T を分けます。

共有フォルダーで名前が見えても開けない場合は、親を含む各ディレクトリの検索権限と ACL を確認します。sticky bit は主に削除や名前変更を制限するため、読み取りの可否とは別に扱います。

参考資料 · [man7.org](https://man7.org/linux/man-pages/man1/chmod.1.html)

関連記事 · [chmod と chown のどちらを調べるか。所有者と権限の読み方](/p/linux-posix-permission-chown-chmod-management/)
