---
slug: "rhel8-haproxy-offline-dnf-repository-deployment"
date: 2026-09-01T10:17:28+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "オフラインの HAProxy 導入前に RPM の不足を見つける"
description: "接続可能な端末で取得した RPM が、隔離した端末では依存関係エラーになることがあります。取得元に既に入っているパッケージが手掛かりです。"
tags: ["HAProxy", "Linux", "Configuration"]
aliases: ["/p/airgapped-kubespray-rpm-repository-setup/", "/tags/dnf/", "/tags/dnf/page/1/", "/tags/rpm/", "/tags/rpm/page/1/"]
lastmod: 2026-12-19T18:15:00+09:00
---

接続可能な端末で取得した RPM が、隔離した端末では依存関係エラーになることがあります。取得元に既に入っているパッケージが手掛かりです。

## 対象に近い検証機で照合する

同じ OS の版とアーキテクチャの検証機を使います。信頼できる配布元の鍵を照合済みとし、rpms に今回の候補だけを置きます。

```bash
rpm -E '%{_arch}'
rpm -K ./rpms/*.rpm
dnf --disablerepo='*' --assumeno install ./rpms/*.rpm
```

## 確認を断った終了と解決失敗を区別する

署名が検証できなければ配布元と鍵を確認します。署名検査を無効にして進まないでください。

--assumeno はトランザクションを承認しません。終了コードだけで判断せず、不足する依存名が出たか、インストール予定の一覧まで進んだかを見ます。

取得側では download プラグインの --resolve と --alldeps を組み合わせると導入済みの依存も取得対象になります。Kubespray 用の資材では別途コンテナイメージの一覧も必要です。

参考資料 · [dnf-plugins-core.readthedocs.io](https://dnf-plugins-core.readthedocs.io/en/latest/download.html)

関連記事 · [閉域 GitLab CI で Harbor のイメージ取得が止まる場所](/p/airgap-gitlab-ci-harbor-pipeline/)
