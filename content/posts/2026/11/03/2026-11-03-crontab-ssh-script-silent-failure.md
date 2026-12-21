---
title: "cron で入力ファイルだけ見つからないときの作業ディレクトリ"
slug: "crontab-ssh-script-silent-failure"
date: "2026-11-03T11:00:51+09:00"
lastmod: "2026-12-19T07:35:00+09:00"
draft: false
image: ""
description: "絶対パスで起動した同じスクリプトの結果が、呼び出した場所によって変わる例です。"
categories: ["Linux System Admin"]
tags: ["Cron", "Linux"]
author: "K-Life Hack"
aliases: ["/tags/shell/", "/tags/shell/page/1/"]
---

スクリプトを絶対パスで指定しても、中に書いた `./state.txt` の基準は呼び出し元の作業ディレクトリです。SSH でプロジェクトに移動してから実行すると、定期処理との違いを見落とすことがあります。

## 作業場所だけを変える

Debian 13 のシェルで次のファイルを実行しました。実際の cron 環境を想定して決め打ちせず、2種類の作業場所を明示します。

```sh
set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
mkdir "$d/app"
echo ready > "$d/app/state.txt"
cat > "$d/app/job.sh" <<'SH'
if [ -r ./state.txt ]; then
    cat ./state.txt
else
    echo missing
fi
SH
(cd "$d/app" && sh "$d/app/job.sh")
(cd "$d" && sh "$d/app/job.sh")
```

```text
ready
missing
```

どちらも同じ job.sh を開いています。2回目に変わるのは相対パスの解決先だけです。

## 開始時に基準を固定する

この例なら、呼び出す側で次のように書けます。

```sh
(cd "$d/app" && sh ./job.sh)
```

サブシェルを使うので元のシェルの作業場所は変わりません。実際のジョブでは `$d/app` を常設のプロジェクトパスに置き換えます。入力と出力を別々に管理する場合は、設定ファイルで両方の絶対パスを指定する方が分かりやすくなります。

## 何が見つからないかで調査を分ける

- 入力ファイルなら、ジョブの先頭で `pwd` を記録し、その場所から対象を読めるか確認します。
- コマンド名なら、[PATH と終了コード127の比較](/p/linux-crontab-schedule-troubleshooting/)を試します。
- 出力だけが見当たらなければ、リダイレクトを処理するシェルがいつディレクトリを移動したかを確認します。
