---
slug: "container-security-scanning-cicd-automation"
date: 2026-05-30T10:33:07+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "CI のイメージスキャンで検出ゼロと検査失敗を区別する"
description: "検査対象のダイジェスト、脆弱性 DB の更新時刻、終了条件を記録します。レポートが作られなかった場合を検出ゼロとして数えないようにします。"
tags: ["Docker", "CI", "JSON"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/container-security/", "/tags/container-security/page/1/", "/tags/trivy/", "/tags/trivy/page/1/", "/tags/cicd-pipeline/", "/tags/cicd-pipeline/page/1/"]
---

CI の画面で「検出 0 件」と「結果ファイルなし」を同じ緑色で表示すると、取得エラーのたびに誤った合格が出ます。ここでは検査の完了とリリースの可否を別々に判定します。

## 先に戻り値の契約を決める

対象は Trivy の脆弱性検査だけです。`IMAGE` には検証用に承認されたイメージをダイジェスト指定で渡します。結果を取り違えないよう実行ごとに空のディレクトリを作ります。Bash と jq を使い、検出時の終了値をこのスクリプト専用の 42 にします。

```bash
set -eu
: "${IMAGE:?set IMAGE to a test image pinned by digest}"
work=$(mktemp -d)
report="$work/report.json"
echo "report path: $report"
rc=0
trivy image --scanners vuln --severity HIGH,CRITICAL \
  --format json --output "$report" --exit-code 42 "$IMAGE" || rc=$?
case "$rc" in
  0|42) ;;
  *) echo "scan error ($rc)" >&2; exit 2 ;;
esac
count=$(jq -er '
  .Results | select(type == "array" and length > 0)
  | [ .[] | .Vulnerabilities[]? ] | length
' "$report") || { echo "no usable targets" >&2; exit 2; }
if [ "$rc" = 0 ] && [ "$count" = 0 ]; then
  echo "no matching findings"
elif [ "$rc" = 42 ] && [ "$count" -gt 0 ]; then
  echo "blocked: $count"
  exit 42
else
  echo "inconsistent result" >&2
  exit 2
fi
```

## 判定部分だけを試す

実際のイメージを検査する前に、仮の終了値と JSON で分岐を確認しました。jq 1.7 で、`Results` に対象が一つある場合と配列が空の場合を比較しました。下表はスクリプトの試験で、実イメージの検査結果ではありません。

| Trivy の仮の終了値 | レポートの内容 | ジョブの終了値 |
| --- | --- | --- |
| 0 | 対象あり、該当なし | 0 |
| 42 | 対象あり、1件 | 42 |
| 1 | 前回と同じ形式の正常な JSON | 2 |
| 0 | `Results: []` | 2 |
| 0 | 対象あり、1件 | 2 |

この方針では対象ゼロも要確認です。パッケージを含まないイメージなら妥当な場合もあります。仕組みを把握してから例外を定義してください。JSON の全スキーマや対象の網羅性はこの短い検査だけでは確認できません。

## CI に渡す記録

失敗時にも、検査ツールの版、DB 更新時刻、対象のダイジェストと生の終了値を追えるようにします。レポートは閲覧権限を限定し、CI の終了時に保存先と保持期間を管理します。0 は指定した重大度の検出がなかった意味に限定します。

## 参考資料と次の手順

- [Trivy · Exit code](https://trivy.dev/latest/docs/configuration/others/)
- [Trivy · JSON reports](https://trivy.dev/docs/latest/configuration/reporting/)
- [Docker でイメージを更新しても古い画面が残るとき](/p/docker-image-orchestration-and-persistence/)
