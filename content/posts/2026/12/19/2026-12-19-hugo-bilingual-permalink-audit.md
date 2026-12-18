---
title: "Hugo の翻訳漏れを探す。日本語157件と英語155件を照合した記録"
slug: "hugo-bilingual-permalink-audit"
date: "2026-12-19T07:32:00+09:00"
lastmod: "2026-12-19T07:35:00+09:00"
draft: false
image: ""
description: "K-Life Hack の検索用 JSON を Python で比較し、記事数の差に隠れた2つの URL を突き止めました。"
categories: ["DevOps Logistics"]
tags: ["Hugo", "Python", "i18n"]
author: "K-Life Hack"
---

日本語が157件、英語が155件。差は2件ですが、英語にしかない記事が1件あれば、日本語だけの記事は3件です。2026年12月19日、K-Life Hack の記事を整理する前に、両方の一覧を照合しました。

## 比較するのは記事の URL

このサイトは日本語を `/p/記事名/`、英語を `/en/p/記事名/` で公開しています。検索用 JSON には紹介や免責事項のページも含まれるため、記事のパスだけを取り出しました。タイトルは翻訳で変わるので照合には使いません。

リポジトリ直下で次のスクリプトを実行します。Python 3.12.16 の標準ライブラリだけで動き、ネットワーク接続もファイルの書き換えも行いません。

```python
import json
from pathlib import Path

def slugs(path, prefix):
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    keys = [r["permalink"][len(prefix):].rstrip("/")
            for r in rows if r["permalink"].startswith(prefix)]
    if len(keys) != len(set(keys)):
        raise ValueError(f"duplicate permalink in {path}")
    return set(keys)

ja = slugs("docs/index.json", "/p/")
en = slugs("docs/en/index.json", "/en/p/")
if not ja or not en:
    raise SystemExit("Check the index files and URL prefixes")
print("ja", len(ja), "en", len(en), "pairs", len(ja & en))
print("ja only", sorted(ja - en))
print("en only", sorted(en - ja))
```

```text
ja 157 en 155 pairs 155
ja only ['k6-prometheus-grafana-load-testing', 'linux-firewall-management-systems-analysis']
en only []
```

この出力は整理前のものです。英語155件すべてに対応する日本語の記事がありました。差分に残った2件は、対応を分けました。

| 日本語のみの項目 | 確認した内容 | 対応 |
| --- | --- | --- |
| k6 負荷テスト | 4xx まで成功に含める設定で、目的の応答を判別できない | 公開を停止 |
| ファイアウォール管理 | 別の記事と対象の4ツールが重複 | [比較記事](/p/linux-firewall-management-implementation-note/)に集約 |

## 自分のサイトで使う場合

[日本語の索引](/index.json)と[英語の索引](/en/index.json)はこのサイト独自の出力です。標準の Hugo プロジェクトに同じファイルがあるとは限りません。出力先が `public` ならパスを変更し、先頭の一件で `permalink` が相対パスか完全な URL かを確認してください。

言語ごとに別の slug を付ける運用では、共通の翻訳 ID を索引に追加して比較します。同じ URL が両方にあっても本文が正しく訳されているかは別の問題です。今回は英語側の本文に日本語が残っていないかも別に確認しました。

## 次回のビルドで見る数字

新しい記事を両方の言語で公開すると、両方の件数と共通件数がそれぞれ1増えます。片方だけ増えたら、公開日時、draft、ファイル名の言語コードを順に確認します。削除した記事の転送先は索引に載らないため、旧 URL も個別に開いて確認します。
