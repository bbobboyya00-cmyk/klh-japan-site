---
slug: "linux-posix-permission-chown-chmod-management"
date: 2026-09-15T10:09:24+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "chmod と chown のどちらを調べるか。所有者と権限の読み方"
description: "ファイルを編集できても置き換えられない場合は、親ディレクトリも確認します。保存時に一時ファイルを作って名前を変えるエディタでは、ファイル単体の書き込み権限だけでは足りません。"
tags: ["Linux", "Permissions"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/chmod/", "/tags/chmod/page/1/", "/tags/chown/", "/tags/chown/page/1/", "/tags/linux-permissions/", "/tags/linux-permissions/page/1/"]
---

ファイルを編集できても置き換えられない場合は、親ディレクトリも確認します。保存時に一時ファイルを作って名前を変えるエディタでは、ファイル単体の書き込み権限だけでは足りません。

## 変更せずに三つの情報を集める

対象の利用者で、検証用ファイルとその親を調べます。GNU/Linux での例です。

```bash
id
stat -c '%U %G %A %n' . ./report.txt
namei -l ./report.txt
```

最初は実行中の利用者とグループ、次は所有者とモード、最後はパスの各要素です。グループ追加直後なら、既存セッションに反映されていない場合もあります。

## 例：ファイルは 0644、親は 0750

ファイルの所有者でなくても通常は読み取りのビットがありますが、親ディレクトリの所有者でも所属グループでもない利用者には、親を通過する権限がありません。ファイルだけを変更しても到達できません。

所有者やグループの割り当てが違う場合は chown、許可する操作が違う場合は chmod の対象です。ACL がある場合はその有効権限も確認します。変更前に現在値と必要な操作を記録し、再帰変更は避けます。

## 関連資料

- [man7.org · chmod.1](https://man7.org/linux/man-pages/man1/chmod.1.html)
- [Linux の権限表示で s と S、t と T はどう違う？](/p/linux-special-permissions-architecture-audit/)
