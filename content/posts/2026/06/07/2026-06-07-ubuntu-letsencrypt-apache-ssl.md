---
slug: "ubuntu-letsencrypt-apache-ssl"
date: 2026-06-07T10:06:29+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Ubuntu の Certbot 更新予約を二重に登録しないための確認"
description: "Apache の証明書を更新したいとき、最初に確認するのは更新プログラムを誰が起動しているかです。追加の cron を書く前に既存の予約を調べます。"
tags: ["Cron", "Certbot", "Apache", "TLS"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/ubuntu/", "/tags/ubuntu/page/1/"]
---

Apache の証明書を更新したいとき、最初に確認するのは更新プログラムを誰が起動しているかです。追加の cron を書く前に既存の予約を調べます。

## タイマーと実行履歴を分けて見る

systemd を使う構成の例です。最初に表示されたユニット名に合わせて後続の名前を変更してください。Snap 版などでは名称が異なります。

```bash
systemctl list-timers --all | grep -i certbot
systemctl status certbot.timer --no-pager
journalctl -u certbot.service -n 20 --no-pager
```

## 次回予定があっても更新済みとは限らない

NEXT は次の起動予定です。前回の起動結果はサービス側のログで確認します。更新期限に達していないため何も変更せず終了することもあります。

タイマーが見つからない場合は、導入元とシステム側の cron 設定も調べます。一般ユーザーの crontab だけでは全体を確認できません。

更新の成功時だけ Apache を再読み込みする場合は deploy hook の設定を確認します。更新後に外部から見える期限は別途確認し、起動時刻と混同しないようにします。

参考資料 · [eff-certbot.readthedocs.io](https://eff-certbot.readthedocs.io/en/stable/using.html)

関連記事 · [EC2 で Certbot が更新したのに古い証明書が表示されるとき](/p/aws-ec2-certbot-ssl-setup/)
