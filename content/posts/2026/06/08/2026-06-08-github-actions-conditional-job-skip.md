---
slug: "github-actions-conditional-job-skip"
date: 2026-06-08T14:15:57+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "GitHub Actions の必須チェックが Pending のままになる条件"
description: "ワークフロー自体が起動しなかった場合と、開始後に特定ジョブをスキップした場合を分けます。変更パスを一つずつ変えて、必須チェック名が実際に生成されるか確認します。"
tags: ["GitHub-Actions", "CI"]
lastmod: 2026-12-21T15:00:00+09:00
---

必須チェックが Pending のままなら、待っているチェックの名前とコミットを控え、Actions にその実行が存在するかを確認します。実行がない場合と、実行はあるがランナーを待っている場合では、対処が異なります。

## まず同じ変更で比較する

| 見え方 | 確認する場所 | 次の比較 |
| --- | --- | --- |
| 文書だけを変えた PR に実行がない | `paths`、`paths-ignore`、対象ブランチ | 同じベースでソースだけを変更した PR |
| 実行はあるがジョブが skipped | ジョブの `if` と `needs` | そのジョブで本当にテストしたか |
| 実行は成功したのに Pending | 必須チェック名、提供元、対象 SHA | 名前を変える前のルールが残っていないか |
| キューに入れた後だけ Pending | `merge_group` の購読 | PR とマージグループの実行を分ける |

ワークフロー全体が条件で除外されると、必要な結果が報告されずに待機が続くことがあります。一方、ジョブのスキップは成功扱いになり得るため、テストを実行した証拠にはできません。

## 必須テストをパス条件から切り離す

以下は `main` 向けで、マージキューも使う Python プロジェクトの例です。標準ライブラリだけで動くテストを `tests/test_*.py` に用意します。キューを使わない場合、`merge_group` の部分は不要です。

```yaml
name: Python checks
on:
  pull_request:
    branches: [main]
  merge_group:
    types: [checks_requested]
permissions:
  contents: read
jobs:
  unit:
    name: python-unit
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python3 -m unittest discover -s tests -v
```

テスト用リポジトリで、文書だけの変更でも実行ができるか、さらに既知の失敗を入れた変更で赤になるか確認します。`unittest` はテスト0件でも成功し得るので、ログの件数も見ます。

チェックを通す目的で PR の件名から必須テストを省略したり、件名を直接シェルに展開したりしません。高コストの任意処理を分ける場合も、必須ジョブの名前と意味を一定にします。

## 参考資料と次の手順

- [GitHub · Required checks](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks)
- [GitHub · Script injections](https://docs.github.com/en/actions/concepts/security/script-injections)
- [マージ後に GitHub Actions のテストが消えたら](/p/github-actions-ci-pipeline-diagnostics-merge-resolution/)
- [セルフホストランナーを切り替える前に、どこまで確認できるか](/p/github-actions-self-hosted-runner-migration/)
