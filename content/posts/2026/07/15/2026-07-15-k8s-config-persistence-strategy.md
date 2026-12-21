---
slug: "k8s-config-persistence-strategy"
date: 2026-07-15T10:11:40+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Pod を作り直した後、設定とデータはどこに残るか"
description: "一つの設定値と一つの保存ファイルを選び、Pod の外にある参照元をたどります。設定を配布する仕組みと書き込み結果の保存先を分けると、消えた理由を絞れます。"
tags: ["Kubernetes", "Storage", "Configuration"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/configmap/", "/tags/configmap/page/1/", "/tags/pvc/", "/tags/pvc/page/1/"]
---

一つの設定値と一つの保存ファイルを選び、Pod の外にある参照元をたどります。設定を配布する仕組みと書き込み結果の保存先を分けると、消えた理由を絞れます。

> 以下のログと数値は読み方を示す例です。環境ごとに出力は異なります。

## 設定管理の分離：ConfigMapの導入

アプリケーションの動作を制御する環境変数や設定ファイルをコンテナイメージに含める（Baking）手法は、環境ごとのイメージ作成を強いるため、デプロイパイプラインの柔軟性を著しく低下させます。ConfigMapを利用することで、イメージを不変（Immutable）に保ちながら、実行時に設定を注入することが可能になります。

### ConfigMapの作成と注入

まず、実務的な設定データを持つConfigMapを定義します。

```bash
# リテラルからのConfigMap作成例
kubectl create configmap app-config --from-literal=APP_ENV=production --from-literal=LOG_LEVEL=info
```

作成されたConfigMapをPodに注入する方法には、主に「環境変数」と「ボリュームマウント」の2種類が存在します。

#### 1. 環境変数による注入

単純なキー・バリュー形式の設定に適しています。

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: backend-api
spec:
  containers:
  - name: api-container
    image: backend-service:v1.2.0
    env:
    - name: APP_ENVIRONMENT
      valueFrom:
        configMapKeyRef:
          name: app-config
          key: APP_ENV
```

#### 2. ボリュームマウントによる注入

nginx.confやapplication.yamlなどの複雑な設定ファイルを扱う場合に適しています。ConfigMapの内容がファイルとしてディレクトリ内に展開されます。

```yaml
spec:
  containers:
  - name: web-server
    image: nginx:1.25
    volumeMounts:
    - name: config-volume
      mountPath: /etc/config
  volumes:
  - name: config-volume
    configMap:
      name: app-config
```

## データ永続化の抽象化：PVとPVC

データベースのストレージやログ出力先など、Podのライフサイクルを超えて維持されるべきデータについては、Persistent Volume (PV) と Persistent Volume Claim (PVC) による抽象化レイヤーを構築します。

- <b>Persistent Volume (PV)</b>: クラスター内の物理ストレージ実体。管理者によってプロビジョニングされます。
- <b>Persistent Volume Claim (PVC)</b>: ユーザーによるストレージ要求。必要な容量やアクセスモード（ReadWriteOnceなど）を指定します。

この分離により、開発者は背後のストレージ基盤（NFS、クラウドのブロックストレージ等）を意識することなく、標準化されたインターフェースで永続ストレージを利用できます。

## ワークロード管理と自己修復

設定とデータが分離されたPodは、コントローラーによって管理されることで真の可用性を獲得します。

1. <b>Deployment</b>: 指定されたレプリカ数を維持し、ローリングアップデートやロールバックを自動化します。
2. <b>ReplicaSet</b>: Podの生存状態を監視し、異常終了したPodを即座に再作成する自己修復（Self-healing）メカニズムを提供します。
3. <b>DaemonSet</b>: ログ収集エージェントやモニタリングツールなど、すべてのノードで一様に実行されるべきPodの配置を保証します。

## 問題の切り分け

実務環境で直面する代表的な課題と解決策を以下に示します。

- <b>ConfigMap更新の反映遅延</b>: 環境変数として注入された設定は、Podの再起動なしには更新されません。ボリュームマウントの場合、Kubeletの同期サイクル（デフォルト約1分）に従って更新されますが、アプリケーション側でファイルの変更を監視（Watch）するロジックが必要です。
- <b>PVCのBinding失敗</b>: PVCがPending状態から遷移しない場合、要求されたaccessModesやstorageClassNameが既存のPVまたはStorageClassと一致しているか確認してください。
- <b>権限エラー</b>: ボリュームマウントされたディレクトリに対して、コンテナ内の非ルートユーザーが書き込み権限を持たない場合があります。securityContextのfsGroupを設定することで解決可能です。

## 動作確認の例

デプロイ後の整合性を確認するための標準的な検証コマンドです。

```text
# ConfigMapのデータ整合性確認
$ kubectl describe configmap app-config

# コンテナ内環境変数の注入確認
$ kubectl exec -it backend-api -- env | grep APP_
APP_ENVIRONMENT=production

# ボリュームマウントの状態確認
$ kubectl exec -it web-server -- ls -l /etc/config
total 0
lrwxrwxrwx 1 root root 14 Jul 15 10:00 APP_ENV -> ..data/APP_ENV

# PVCのバインド状態確認
$ kubectl get pvc
NAME         STATUS   VOLUME                                     CAPACITY   ACCESS MODES   STORAGECLASS   AGE
data-claim   Bound    pvc-550e8400-e29b-41d4-a716-446655440000   10Gi       RWO            standard       5m
```

## 関連資料

- [kubernetes.io](https://kubernetes.io/docs/concepts/storage/persistent-volumes/)
- [StatefulSet で Pod 名は同じなのにデータが違う場合](/p/k8s-statefulset-architecture-storage/)
