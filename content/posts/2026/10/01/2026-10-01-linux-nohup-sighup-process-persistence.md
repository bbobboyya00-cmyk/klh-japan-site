---
slug: "linux-nohup-sighup-process-persistence"
date: 2026-10-01T10:14:28+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "nohup で起動した処理のログが見つからないとき"
description: "端末を閉じる前に、標準出力と標準エラーの行き先を別々に確認します。& は処理をバックグラウンドに回しますが、異常終了後の再起動は行いません。"
tags: ["nohup", "sighup", "linux-process"]
lastmod: 2026-12-19T18:15:00+09:00
---

端末を閉じる前に、標準出力と標準エラーの行き先を別々に確認します。& は処理をバックグラウンドに回しますが、異常終了後の再起動は行いません。

> 以下のログと数値は読み方を示す例です。環境ごとに出力は異なります。

## プロセス構造とSIGHUP伝播メカニズム

SSHクライアントを介してLinuxシステムにログインすると、OSは対話型シェルをセッションリーダーとして割り当てます。このシェル上でコマンドを実行すると、`fork()` および `exec()` システムコールを通じて子プロセスが生成され、同一のプロセスグループに所属します。

```
[ SSH ターミナルセッション ]
            │
    (セッションリーダー生成)
            │
        [ Shell ]
            │ (fork / exec)
            ▼
   [ 子プロセスグループ ]
            │
   ┌────────┴────────┐
   │ SSH切断 / TTY離脱 │
   └────────┬────────┘
            │
            ▼
    SIGHUP (Signal 1) 送信
            │
   ┌────────┴────────┐
   │                 │
nohup なし        nohup あり
   │                 │
   ▼                 ▼
デフォルト動作:    SIG_IGN による無視
プロセス終了          │
                     ▼
            孤立プロセスの発生
                     │
                     ▼
           PID 1 (systemd) 移管
           (バックグラウンド永続化)
```

### 1. SIGHUP (Signal ID 1) の発生

制御ターミナルが切断されると、カーネルはセッションリーダーの終了を検知し、該当プロセスグループに属する全プロセスへ `SIGHUP`（Signal 1）をブロードキャストします。POSIX標準において、`SIGHUP` を受信したプロセスのデフォルト動作は自己終了です。

### 2. nohup によるシグナルハンドラ変更

`nohup` コマンドは、対象バイナリの実行前にカーネルレベルでシグナル処理テーブル（Signal Vector）を変更し、`SIGHUP` に対するアクションを `SIG_IGN`（Signal Ignore）に設定します。これにより、親シェルが終了して `SIGHUP` が届いた場合でも、シグナルは棄却されプロセスは動作を継続します。

### 3. 親プロセスの再割り当て (Reparenting)

親シェルが消滅して孤立した（Orphaned）プロセスは、Linuxカーネルにより自動的に初期化プロセスである `PID 1`（`systemd` または `init`）へ親プロセス（PPID）が付け替えられます。この段階で、プロセスはターミナル依存から完全に脱却したデーモン型プロセスへと遷移します。

---

## 運用環境における実行コマンド構造

本番環境で安全にバックグラウンド実行を維持するためには、標準入出力ストリームの切り離しとエラーログの統一が不可欠です。

```bash
nohup java -jar my-application.jar > app.log 2>&1 &
```

### コマンド構成要素のパラメータ明細

| パラメータ / 構文 | 技術的機能と解説 |
| :--- | :--- |
| `nohup` | ターゲットバイナリ実行前に `SIGHUP` のシグナルハンドラを `SIG_IGN` に登録する。 |
| `java -jar my-application.jar` | 実行対象となるプロセスコマンド。 |
| `> app.log` | 標準出力（`stdout` / ファイルディスクリプタ 1）を指定ログファイルへリダイレクトする。 |
| `2>&1` | 標準エラー（`stderr` / ファイルディスクリプタ 2）の出力先を標準出力（1）のストリームへ統合する。 |
| `&` | シェルのジョブ制御層でプロセスをバックグラウンドジョブテーブルへ移し、標準入力（`stdin`）を解放する。 |

<b>注意 (ストリーム統合):</b>
`2>&1` を省略した場合、アプリケーションの致命的なスタックトレース等のエラーログがファイルに記録されず、障害解析時の証拠が喪失する可能性があります。

---

## 検証プロトコルおよびターミナル出力ログ

プロセスが正しく制御ターミナルから切り離され、PID 1に移管されたかを確認するための検証プロトコルです。

```text
$ nohup java -jar my-application.jar > app.log 2>&1 &
[1] 48291

$ pgrep -f my-application.jar
48291

$ ps -ef | grep my-application.jar
appuser    48291 39102  2 14:00 pts/0    00:00:05 java -jar my-application.jar

$ exit
logout
Connection to 192.168.1.50 closed.

# (Re-connect via SSH to verify process status)
$ ps -ef | grep my-application.jar
appuser    48291     1  1 14:01 ?        00:00:12 java -jar my-application.jar

$ ss -tulpn | grep 8080
tcp   LISTEN 0      100              *:8080            *:*    users:(("java",pid=48291,fd=7))

$ curl -I http://localhost:8080/health
HTTP/1.1 200 OK
Content-Type: application/json
Date: Thu, 01 Oct 2026 14:02:00 GMT
```

実行結果の確認において、`TTY` カラムが `pts/0` から `?` に変化し、`PPID`（親PID）が ShellのPID（39102）から `1` に変更されていることが確認できれば、ターミナル切り離しは完了しています。

---

## トラブルシューティング

### 1. ポート競合と重複起動 (java.net.BindException)
バックグラウンドプロセスは標準入力を受け付けないため、`Ctrl + C` 等による手動停止が行えません。プロセスが残留した状態で再起動を試みると、ポートバインドエラーが発生します。

<b>対処ワークフロー:</b>

1. 稼働中プロセスのPID特定:

   ```bash
   pgrep -f my-application.jar
   ```

2. 正常終了シグナル（`SIGTERM` / Signal 15）の送信:

   ```bash
   kill -15 48291
   ```

3. リソース解放が完了しない場合の強制的終了シグナル（`SIGKILL` / Signal 9）の適用:

   ```bash
   kill -9 48291
   ```

### 2. OOM Killerによるプロセス強制終了

`nohup` は `SIGHUP`（Signal 1）を無視する設定を行いますが、OSカーネルのメモリ枯渇時に発動する Linux OOM Killer の `SIGKILL`（Signal 9）は捕捉不可（Non-catchable）です。`nohup.out` にエラーログが記録されずにプロセスが突然消失した場合は、カーネルリングバッファを確認します。

```bash
dmesg -T | grep -i oom
```

### 3. ディスク容量枯渇対策

出力が増え続ける場合は保存期間とローテーションを設定し、エラーを後から確認できるようにします。

```bash
nohup java -jar my-application.jar > /dev/null 2>&1 &
```

---

## 実行モデル比較

| 項目 | 単純バックグラウンド実行 (`&`) | `nohup` + `&` | `systemd` サービス登録 |
| :--- | :--- | :--- | :--- |
| <b>プロンプト返還</b> | 即時 | 即時 | 即時 |
| <b>SIGHUP 耐性</b> | なし (ターミナル切断で終了) | あり (シグナル無視) | あり (完全なプロセス管理) |
| <b>親PID遷移</b> | 実行シェルのPIDを維持 | `PID 1` へ移管 | `PID 1` 直下に配置 |
| <b>OS再起動時自動起動</b> | 非対応 | 非対応 | 対応 (`systemctl enable`) |
| <b>クラッシュ時自動再起動</b> | 非対応 | 非対応 | 対応 (`Restart=always`) |
| <b>推奨用途</b> | 一時的なローカルタスク | 検証環境等での簡易バックグラウンド実行 | 本番環境の永続的マイクロサービス |

---

## 運用時の注意点

`nohup` と `&` を用いた実行モデルは、軽量かつ迅速にプロセスをターミナルから分離する有効な手段です。しかし、OS再起動時の自動復旧や依存関係制御、プロセス障害時の自動再起動が必要な本番運用環境においては、`systemd` ユニットファイル（`/etc/systemd/system/*.service`）によるデーモン管理への移行を検討すべきです。運用要件に応じた適切なシグナルハンドリングとライフサイクル管理を選択することが、インフラストラクチャの安定性に直結します。

## 関連資料

- [man7.org · nohup.1](https://man7.org/linux/man-pages/man1/nohup.1.html)
- [Nginx の再読み込みに失敗したら、再起動する前に何を見るか](/p/systemd-nginx-auto-restart-slack-notification/)
