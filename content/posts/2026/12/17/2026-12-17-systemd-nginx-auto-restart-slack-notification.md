---
title: "Nginx の再読み込みに失敗したら、再起動する前に何を見るか"
slug: "systemd-nginx-auto-restart-slack-notification"
date: "2026-12-17T10:54:01+09:00"
lastmod: "2026-12-19T07:35:00+09:00"
draft: false
image: ""
description: "設定エラーでも応答が続く理由と、systemd の状態・ログ・HTTP 応答を分けて確認する手順。"
categories: ["Linux System Admin"]
tags: ["Linux", "NGINX"]
author: "K-Life Hack"
aliases: ["/tags/systemd/", "/tags/systemd/page/1/"]
---

設定の変更後、ログに `host not found in upstream` が出たのに、サイトは開ける。ここで再起動を急ぐと、それまで応答していたプロセスを止めてしまうことがあります。

## 起動時と再読み込み時の違い

初回起動で設定を読み込めなければ、新しいプロセスはリクエストを処理できません。一方、稼働中のマスターが HUP を受け取り、新しい設定を適用できない場合、Nginx は以前の設定で処理を続けることがあります。変更したルートが動いているかは別に確かめます。

## まず状態を読む

次の例は systemd のサービス名が nginx の環境向けです。サービスを停止するコマンドは含みません。出力に含まれる内部ホスト名や環境変数は、共有前に伏せてください。

```sh
systemctl show nginx -p ActiveState -p SubState -p Result -p NRestarts
systemctl cat nginx
journalctl -u nginx --since "30 minutes ago" --no-pager
```

| 観測した状態 | 次の確認 |
| --- | --- |
| active のまま、旧ルートだけ成功 | 再読み込み時刻のエラーと、サービスが参照している設定ファイル |
| failed、同じ名前解決エラーが繰り返される | upstream 名の綴り、サービス環境での名前解決、依存サービスの起動順 |
| active、対象の URL だけ 502 | 同じ時刻のエラーログと転送先の待ち受け先 |

## 変更を反映する前に

`systemctl cat nginx` で専用の設定パスが指定されていないか確認します。標準構成では `sudo nginx -t` で構文と参照ファイルを検査します。失敗したら新しい設定を直すか、保存した旧設定に戻して再検査します。成功後にだけ、運用手順に従って再読み込みし、古いルートと変更したルートの双方で期待した内容が返ることを確認します。

## 通知をどう判定するか

`Restart=on-failure` はサービスの異常終了に対応する設定です。プロセスが生きたまま旧設定で応答する場合は検知できません。Slack などに通知する場合も、単なる起動通知と、対象 URL の本文まで確認した復旧通知を区別します。ここでは手順を説明しており、実際の障害ログや通知の送信結果は掲載していません。

[NGINX · Controlling nginx](https://nginx.org/en/docs/control.html)
 · [systemd.service](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html)
