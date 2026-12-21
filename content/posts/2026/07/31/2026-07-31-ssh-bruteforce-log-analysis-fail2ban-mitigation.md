---
slug: "ssh-bruteforce-log-analysis-fail2ban-mitigation"
date: 2026-07-31T10:03:37+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Fail2ban が SSH の失敗を数えていないとき"
description: "保存済みのログを使い、対象時刻、認証ログの取得元、フィルターの一致を順に確認します。試験のために実際のログイン失敗を繰り返す必要はありません。"
tags: ["Linux", "SSH", "Logging", "Authentication"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/fail2ban/", "/tags/fail2ban/page/1/"]
---

SSH の失敗がログに3件あって、禁止リストは空。これだけで Fail2ban が読み込みに失敗したとは言えません。ログに残る行、フィルターに一致した行、同じ送信元に対する時間内の一致を分けて調べます。

## 稼働中の jail の値を読む

管理権限のある検証機で、最初の一覧にある jail 名に `sshd` を置き換えます。設定ファイルに書いた値と稼働中の値が違うことがあります。出力に含まれる実際のアドレスは公開しません。

```bash
fail2ban-client status
fail2ban-client status sshd
fail2ban-client get sshd maxretry
fail2ban-client get sshd findtime
fail2ban-client get sshd ignoreip
```

## 架空の時刻で数える

`maxretry=5`、`findtime=600` 秒、同じ送信元が除外対象でない場合の例です。各時刻がフィルターに1回ずつ一致したと仮定します。

| 同一送信元の失敗時刻 | 最後の失敗時の対象件数 | 判断 |
| --- | --- | --- |
| 10:00、10:02、10:04 | 3 | まだ閾値に届かない |
| 上記に 10:05、10:06 を追加 | 5 | 禁止処理を確認する段階 |
| 10:00、10:02、10:04、10:05、10:11 | 4 | 10:00 は範囲外 |

表の3行は独立した例です。jail 全体の累計を個々の送信元の回数として読まないでください。実サーバーに失敗ログインを繰り返す必要はありません。

## 読み込み、照合、処理を分ける

ファイルを使う構成なら `fail2ban-client get sshd logpath` で対象を確認します。systemd バックエンドなら `fail2ban-client get sshd journalmatch` と実際の journal のサービス名を比較します。

匿名化したログのコピーを `fail2ban-regex sample.log sshd` に渡すと標準フィルターとの照合を確認できます。実際の jail が独自の設定なら結果は変わります。照合されるのに禁止が機能しない場合、除外設定、時刻、すでに解除された可能性、アクションの失敗を順に確認します。

## 参考資料と次の手順

- [Fail2ban · jail.conf](https://manpages.debian.org/trixie/fail2ban/jail.conf.5.en.html)
- [Fail2ban · client](https://manpages.debian.org/trixie/fail2ban/fail2ban-client.1.en.html)
- [auditd の記録が転送先にだけ届かない場合](/p/linux-process-audit-rsyslog-implementation/)
