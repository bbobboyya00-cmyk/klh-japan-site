---
title: "systemdユニット拡張によるNginxプロセス自動復旧とSlack障害通知フックの構築"
slug: "systemd-nginx-auto-restart-slack-notification"
date: 2026-12-17T10:54:01+09:00
draft: false
lastmod: 2026-12-19T06:00:00+09:00
image: ""
description: "Nginx起動時のDNS解決失敗によるプロセス停止をsystemdの自動再起動とSlack notificationフックで対策するインフラ構成ノート。"
categories: ["Linux System Admin"]
tags: ["systemd", "nginx", "auto-restart", "slack-webhook", "linux-service"]
author: "K-Life Hack"
---

## 1. 起動失敗と復旧の遅れ

インフラストラクチャの規模が拡大するにつれ、Webサーバーやリバースプロキシプロセスの停止は回避すべき重要な課題となります。特にNginxの起動時やリロード時にアップストリームDNSが一時的に応答しない場合、Nginxは <code>nginx: [emerg] host not found in upstream</code> エラーを出力して即座に終了します。

ネットワークやDNSの疎通が復旧した後もプロセスが自動再開されない場合、手動介入が行われるまでサービス停止が継続するリスクが存在します。原因特定自体が数分で完了する問題であっても、検知までの遅延が障害全体の大部分を占めることになります。本構成ノートでは、systemdのユニットオーバーライド機能を活用した自動プロセス復旧（Auto-Restart）および <code>ExecStopPost</code> / <code>ExecStartPost</code> フックを用いた軽量なSlack通知システムの構築手順と運用上の注意点を解説します。

---

## 2. NginxのDNS名前解決トラップとシステム動作

Nginxは標準的な構成において、起動時に <code>upstream</code> ブロックへ指定されたホスト名のDNS解決を1度だけ実行する動作仕様を持っています。

```
[Nginx Startup] ──&gt; [Queries DNS for Upstream Hostnames] ──&gt; [DNS Unresponsive] ──&gt; [Nginx Fatal Crash]
```

起動直後のタイミングでDNSサーバーに到達できない場合、Nginxは異常終了（Exit Status &gt; 0）します。この問題は設定ファイルの文法エラーではなく、一時的なネットワークの疎通障害に起因するため、ネットワーク復旧後にプロセスを再起動する仕組みが必要です。プロセス制御レイヤーで自動再試行を行うことで、過渡的なDNSダウンによるサービス障害を防ぐことができます。

---

## 3. systemd Unit Overrideによる自動再起動設定

パッケージ管理下の <code>/lib/systemd/system/nginx.service</code> を直接編集すると、パッケージ更新時に変更が上書きされます。そのため <code>systemctl edit nginx</code> を使用してドロップインのオーバーライドファイルを生成します。

```bash
sudo systemctl edit nginx
```

以下のオーバーライド設定を注入します。

```ini
[Service]
Restart=on-failure
RestartSec=1s
ExecStopPost=-/usr/local/bin/nginx-slack.sh down
ExecStartPost=-/usr/local/bin/nginx-slack.sh up

[Unit]
StartLimitIntervalSec=0
```

### パラメーターの役割と制約

<code>Restart=on-failure</code> は、正常終了（exit code 0 や <code>systemctl stop</code>）以外の異常終了やシグナル受信時のみ再起動を実行します。<code>RestartSec=1s</code> は、プロセス停止から再起動試行までのバックオフ時間を1秒に設定します。<code>StartLimitIntervalSec=0</code> は、systemdのデフォルト再起動回数制限（StartLimitBurst）を無効化します。長時間のDNS障害時にも再起動試行を継続維持するために必須のパラメーターです。

設定の適用と反映確認コマンドは以下の通りです。

```bash
sudo systemctl daemon-reload
sudo systemctl restart nginx
sudo systemctl show nginx -p Restart -p StartLimitIntervalSec
```

---

## 4. イベント駆動型Slack通知スクリプトの実装

単にプロセスを自動再起動するだけでなく、異常検知時にエンジニアへ通知を行う構成を実装します。crontabによる定期ポーリングではなく、systemdのサービス実行フック（<code>ExecStopPost</code>, <code>ExecStartPost</code>）を利用してイベント駆動型で通知スクリプトを呼び出します。

スクリプト呼び出し時のプレフィックス <code>-</code>（例: <code>- /usr/local/bin/nginx-slack.sh</code>）は、通知スクリプトが失敗した場合でもNginxプロセスの管理自体をブロックさせないためのエラー無視フラグです。

<code>/usr/local/bin/nginx-slack.sh</code> の実装コードは以下の通りです。

```bash
#!/bin/bash
# Path: /usr/local/bin/nginx-slack.sh
# Permissions: root:root 700

WEBHOOK="https://hooks.slack.com/services/YOUR/MANAGED/WEBHOOK_URL"
MARK=/run/nginx-alert.down
HOST=$(hostname)

send() {
  curl -s -m 5 -X POST -H 'Content-type: application/json' \
    --data "{\"text\":\"$1\"}" "$WEBHOOK" &gt;/dev/null
}

case "$1" in
  down)
    # 正常な管理者操作による停止（systemctl stop）の場合は通知しない
    [ "$SERVICE_RESULT" = "success" ] &amp;&amp; exit 0

    # スパム防止：10分（600秒）以内の連続通知を抑制
    if [ -f "$MARK" ] &amp;&amp; [ $(( $(date +%s) - $(stat -c %Y "$MARK") )) -lt 600 ]; then
      exit 0
    fi

    touch "$MARK"
    send "🚨 [$HOST] nginx process aborted unexpectedly (result=$SERVICE_RESULT) - Initiating auto-restart sequence."
    ;;

  up)
    # 過去に障害状態（フラグファイルが存在）でない場合は復旧通知を出さない
    [ -f "$MARK" ] || exit 0

    rm -f "$MARK"
    send "✅ [$HOST] nginx process recovered and operating normally."
    ;;
esac
```

実行権限の付与を行います。

```bash
sudo chmod 700 /usr/local/bin/nginx-slack.sh
sudo chown root:root /usr/local/bin/nginx-slack.sh
```

### スクリプトのロジック構造

<code>SERVICE_RESULT</code> 環境変数は、systemdがフックプロセスに渡す内部変数です。<code>systemctl stop</code> 実行時は <code>success</code> となるため、手動保守時の誤アラートを確実に回避します。フラグファイル（<code>/run/nginx-alert.down</code>）は異常停止時のみ作成され、再起動成功時に削除されます。これにより、通常OS起動時や手動起動時に復旧通知が誤送信されるのを防止します。さらに、10分間のタイムスタンプ比較によるクールダウン機構を搭載し、DNS障害が継続して再起動ループに陥った際のWebhookスパムを防ぎます。

---

## 5. Troubleshooting

障害発生時やテスト時に直面する代表的な設定上の摩擦要因（Friction Points）と対処法をまとめます。

### systemctl stop によるテストの失敗

<code>systemctl stop nginx</code> を実行しても <code>Restart=on-failure</code> の条件を満たさないため、自動再起動およびダウン通知は発動しません。動作確認を行う場合は、<code>kill -9</code> でマスタープロセスを直接終了させる必要があります。

### Webhookの無応答によるプロセス遅延

<code>curl</code> に <code>-m 5</code>（タイムアウト5秒）を指定しない場合、ネットワーク障害時に通知処理がハングアップする恐れがあります。また、systemd側の <code>ExecStopPost=-</code> の記述を漏らすと、通知処理の終了コードがsystemdのステータス遷移に影響を与えます。

### 再起動上限による監視停止

<code>StartLimitIntervalSec=0</code> を設定し忘れると、systemdはデフォルトのレート制限（10秒間に5回など）によって再起動を諦め、サービスを <code>failed</code> 状態で永久停止させます。

---

## 6. Terminal Verification Protocols

設定適用後の状態確認および障害シミュレーションの検証ログ例です。

```text
$ sudo systemctl daemon-reload
$ systemctl show nginx -p Restart -p StartLimitIntervalSec

Restart=on-failure
StartLimitIntervalSecUSec=0

$ sudo kill -9 $(cat /run/nginx.pid)
$ sleep 2
$ systemctl status nginx.service

● nginx.service - A high performance web server and a reverse proxy server
     Loaded: loaded (/lib/systemd/system/nginx.service; enabled; vendor preset: enabled)
    Drop-In: /etc/systemd/system/nginx.service.d
             └─override.conf
     Active: active (running) since Thu 2026-12-17 10:15:02 UTC; 1s ago
    Process: 14205 ExecStopPost=/usr/local/bin/nginx-slack.sh down (code=exited, status=0/SUCCESS)
    Process: 14208 ExecStartPost=/usr/local/bin/nginx-slack.sh up (code=exited, status=0/SUCCESS)
   Main PID: 14207 (nginx)
      Tasks: 3 (limit: 4663)
     Memory: 4.2M
        CPU: 12ms
     CGroup: /system.slice/nginx.service
             ├─14207 nginx: master process /usr/sbin/nginx -g daemon on; master_process on;
             ├─14209 nginx: worker process
             └─14210 nginx: worker process
```

---

## 7. Operational Notes

定期保守手順として、保守作業によるNginxの停止は必ず <code>systemctl stop nginx</code> で実行してください。プロセスの <code>kill -9</code> や不適切な終了コマンドの使用は自動復旧ロジックおよびアラート通知を意図せず誘発します。

通知チャネルの疎通テストを行う場合、通知スクリプト単体の検証は環境変数をダミー付与して直接実行することで安全に行えます: <code>sudo SERVICE_RESULT=exit-code /usr/local/bin/nginx-slack.sh down</code>

二重監視の導入として、ホスト内部のsystemdによる自己修復機構に加えて、外部の監視プローブ（GitLab CI Probeや外部HTTP監視ツール）を併用することで、プロセスは生存していてもレスポンスを返さないハングアップ状態にも対処できる堅牢な構成が完成します。