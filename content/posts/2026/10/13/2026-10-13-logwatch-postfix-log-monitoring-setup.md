---
slug: "logwatch-postfix-log-monitoring-setup"
date: 2026-10-13T10:14:11+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Logwatch のレポートが届かない。生成と配送を分けて調べる"
description: "まず同じ集計期間のレポートを端末内で確認します。内容があるなら Postfix のキュー ID と配送結果を追い、ログ全文をメールで再送する前に宛先を点検します。"
tags: ["Cron", "Linux", "Monitoring", "Logging"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/logwatch/", "/tags/logwatch/page/1/", "/tags/postfix/", "/tags/postfix/page/1/", "/tags/syslog/", "/tags/syslog/page/1/"]
---

定期レポートが受信箱にない場合、送信設定を変える前に、対象日のレポートが生成されるかを調べます。朝7時のジョブで「今日」を指定すると、昨夜の障害は対象から外れることがあります。

## メールを送らずに生成を確かめる

Debian 系で Logwatch と Postfix がある場合の例です。実行ユーザーに必要なログの読み取り権限があることを確認します。出力にはアドレスやホスト名が含まれるので、ローカルで確認します。

```bash
command -v logwatch
logwatch --range yesterday --detail low --output stdout
postqueue -p
```

- レポートに対象の記録がない場合は日付、タイムゾーン、ログのローテーション、対象サービスを照合します。配送設定を変えても欠けた記録は戻りません。
- 生成できたら、実際の予約が `--output mail` で送るのか、標準出力を cron 経由で送るのか確認します。後者は `MAILTO`、出力のリダイレクト、利用可能な配送手段にも依存します。
- Postfix のキューに残っていればキュー ID で配送ログと突き合わせます。キューが空でも、すでに引き渡した場合と最初から投入されなかった場合があります。

## 予約の場所で1列変わる

以下は書式の比較用です。二つを同時に登録しません。`reportuser` は例で、実際に存在するユーザー名と実行ファイルのパスを確認します。

```text
# user crontab (crontab -e)
15 7 * * * /usr/sbin/logwatch --range yesterday --output stdout

# /etc/cron.d/ example
15 7 * * * reportuser /usr/sbin/logwatch --range yesterday --output stdout
```

個人の crontab にユーザー名を入れると、その名前がコマンドとして解釈されます。逆に `/etc/cron.d/` ではユーザー欄が必要です。既存の日次処理があるなら、新規登録前にその実行履歴を確認します。

## 参考資料と次の手順

- [Debian · logwatch](https://manpages.debian.org/trixie/logwatch/logwatch.8.en.html)
- [Debian · crontab](https://manpages.debian.org/trixie/cron/crontab.5.en.html)
- [Postfix · postqueue](https://manpages.debian.org/stable/postfix/postqueue.1.en.html)
- [cron でだけ command not found が出るときの PATH の調べ方](/p/linux-crontab-schedule-troubleshooting/)
- [毎月第1月曜日にだけ実行するには？ Debian cron の日と曜日](/p/debian-crontab-system-administration-ops/)
