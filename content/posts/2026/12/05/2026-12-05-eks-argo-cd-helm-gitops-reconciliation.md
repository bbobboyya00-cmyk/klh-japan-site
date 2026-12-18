---
title: "Amazon EKS環境におけるArgo CDとHelmを用いたGitOps同期制御の実装構造"
slug: "eks-argo-cd-helm-gitops-reconciliation"
date: 2026-12-05T10:06:35+09:00
draft: false
lastmod: 2026-12-19T07:35:00+09:00
image: ""
description: "Amazon EKS環境におけるArgo CDとHelmを用いたGitOps運用の設計ノート。ミュータブルタグによる同期障害の抑止機構とコミットハッシュ連動の差分検知制御を解説します。"
categories: ["DevOps Logistics"]
tags: ["argocd", "helm", "eks", "kubectl", "gitops"]
author: "K-Life Hack"
---

Kubernetesクラスタの運用規模がマイクロサービス化に伴って拡大すると、手動の<code>kubectl apply</code>やCIパイプラインからの直接デプロイは構成ドリフトとトレーサビリティの喪失を招きます。クラスタの運用状態（Live State）と設定定義（Desired State）の乖離を防ぎ、人的介入による誤設定を排除するためには、Gitリポジトリを唯一の信頼できる情報源（Single Source of Truth）として宣言的に同期するGitOpsパイプラインの導入が求められます。特にHelmチャートによるマニフェスト共通化とArgo CDによる継続的差分検知を組み合わせる環境では、コンテナイメージのタグ管理や同期ライフサイクルの設計が配信信頼性を左右します。

## デプロイメントライフサイクルの分離構造

GitOpsアプローチでは、ビジネスロジックを管理するアプリケーションリポジトリと、Kubernetesリソースの配備構成を管理するGitOps構成リポジトリを厳密に分離します。CIプロセスが直接EKSクラスタと通信する権限を持たせないことにより、クラスタへの直接変更リスクを遮断します。

```
[Developer]
  │ (1) Feature Branch PR Merge
  ▼
[Application Repo (main)]
  │ (2) CI Pipeline Triggered
  ▼
[Amazon ECR] ──> Container Image Push (Tag: Git Commit SHA)
  │
  │ (3) CI commits new tag to values.yaml
  ▼
[GitOps Repo (Helm Values)]
  │
  │ (4) Polling & Drift Detection (OutOfSync)
  ▼
[Argo CD Controller]
  │ (5) Apply Manifests (Sync Action)
  ▼
[Amazon EKS Cluster] ──> RollingUpdate Execution
```

1. <b>メインラインへの統合</b>: アプリケーションコードの変更はPull Request経由でレビューを経て`main`ブランチへマージされます。
2. <b>ビルドおよびレジストリ登録</b>: CIパイプライン（GitHub Actions、GitLab CIなど）がコンテナイメージをビルドし、コミットSHAを付与してAmazon ECRへプッシュします。
3. <b>GitOpsリポジトリの構成値更新</b>: CIパイプラインはGitOpsリポジトリをチェックアウトし、対象サービスのHelm値定義（`values.yaml`）内の`image.tag`を生成されたコミットSHAで更新してコミットします。
4. <b>ドリフト検出</b>: Argo CDがGitOpsリポジトリの変更を検知し、クラスタ上の実態リソースとの差分を識別して`OutOfSync`ステータスへ遷移します。
5. <b>クラスタへの適用</b>: オペレータによる手動承認または定義された同期ポリシーに基づき、Argo CDがKubernetes APIを経由してマニフェストを反映します。

## Helmテンプレート設計と差分検知のメカニズム

マイクロサービスアーキテクチャでは、Deployment、Service、Ingressなどの基本骨格は共通化し、サービスごとの差異のみをパラメータとして注入する構造をとります。

### 共通テンプレート定義

基底となるHelmテンプレート（`templates/deployment.yaml`）は以下のように抽象化されます。

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ .Release.Name }}-service
  labels:
    app.kubernetes.io/name: {{ .Release.Name }}
spec:
  replicas: {{ .Values.replicaCount }}
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 25%
      maxUnavailable: 0
  selector:
    matchLabels:
      app.kubernetes.io/name: {{ .Release.Name }}
  template:
    metadata:
      labels:
        app.kubernetes.io/name: {{ .Release.Name }}
    spec:
      containers:
        - name: application
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag }}"
          imagePullPolicy: IfNotPresent
          ports:
            - containerPort: {{ .Values.service.targetPort }}
              name: http
          readinessProbe:
            httpGet:
              path: {{ .Values.probes.readiness.path }}
              port: http
            initialDelaySeconds: 5
            periodSeconds: 10
          livenessProbe:
            httpGet:
              path: {{ .Values.probes.liveness.path }}
              port: http
            initialDelaySeconds: 15
            periodSeconds: 20
          resources:
            {{- toYaml .Values.resources | nindent 12 }}
```

### values.yamlによる環境差分の定義

環境別リポジトリまたはディレクトリに配置される`values.yaml`で具体的なタグやリソース制約を指定します。

```yaml
replicaCount: 3

image:
  repository: 123456789012.dkr.ecr.ap-northeast-1.amazonaws.com/profile-api
  tag: "a1b2c3d"

service:
  type: ClusterIP
  port: 80
  targetPort: 8080

probes:
  readiness:
    path: /healthz
  liveness:
    path: /livez

resources:
  limits:
    cpu: 500m
    memory: 512Mi
  requests:
    cpu: 250m
    memory: 256Mi
```

## ミュータブルタグ運用の障害特性とイミュータブル制御

コンテナイメージのタグに`latest`や固定ブランチ名などのミュータブルタグを使用した場合、GitOpsの同期制御ループが破綻します。

Argo CDのドリフト検知アルゴリズムは、Gitリポジトリから生成された期待マニフェスト文字列と、クラスタのAPI Serverが保持するリソース定義の差分評価に基づきます。

$$\Delta = \text{Desired State (Git)} - \text{Live State (EKS)}$$

コンテナレジストリ側で`latest`タグの内容が新しいバイナリに上書きプッシュされても、GitOpsリポジトリ内の`image.tag`が`latest`のままであれば、文字列としての差分は存在しません。Argo CDはクラスタ状態を`Synced`および`Healthy`と判定し、EKSクラスタ上では古いコンテナイメージが動作し続ける問題が発生します。

この問題を排除するため、CIパイプラインで一意なGitコミットSHAをタグとして付与し、Git側の値を直接更新することで、確実にArgo CD側へ状態遷移を通知します。

```
[初期状態]
  ECRタグ: profile-api:a1b2c3d
  Git定義: image.tag = "a1b2c3d"
  同期状態: Synced (Live == Desired)

[新規コミットマージ (e4f5a6b)]
  CI処理: ECRへ profile-api:e4f5a6b をプッシュ
  CI処理: GitOpsリポジトリの image.tag を "e4f5a6b" に更新コミット

[Argo CDの判定]
  Live State:    image: profile-api:a1b2c3d
  Desired State: image: profile-api:e4f5a6b
  同期状態:       OutOfSync (差分検出)
```

同期を実行すると、Kubernetes Deployment Controllerが段階的に新しいPodを起動し、Readiness Probeの成功を確認した後に古いPodを終了するローリングアップデートを安全に進行させます。

## Troubleshooting

GitOps連携において発生しやすい設定齟齬と対応手順を整理します。

### 1. リポジトリ認証エラーおよび同期停止

* <b>事象</b>: Argo CDのアプリケーションステータスが`ComparisonError`となり、`Failed to load target state: rpc error: code = Unknown desc = repository not found`等のログが出力される。
* <b>原因</b>: EKSクラスタ内で稼働するArgo CD Repo Serverが、プライベートGitOpsリポジトリに対するアクセストークンやSSH Deploy Keyの失効、またはネットワーク制約（Security Group、NAT Gatewayの疎通障害）によってGitホストに接続できない。
* <b>対処手順</b>: Secretとして保持されている資格情報の有効性を確認し、Argo CDコントローラの通信ルートを検証します。

```bash
kubectl -n argocd get secrets -l argocd.argoproj.io/secret-type=repository
kubectl -n argocd logs deployment/argocd-repo-server -c argocd-repo-server --tail=50
```

### 2. ECRアクセス権限不足によるImagePullBackOff

* <b>事象</b>: マニフェスト同期は成功するものの、新規作成されたPodが`ImagePullBackOff`または`ErrImagePull`で停止する。
* <b>原因</b>: EKSワーカーノードのIAMロール、またはIRSA（IAM Roles for Service Accounts）にECRに対する`ecr:GetDownloadUrlForLayer`、`ecr:BatchGetImage`等の読み取り権限が不足している。
* <b>対処手順</b>: 対象ノードグループのIAMロールまたは対象NamespaceのServiceAccountに関連付けられたIAMポリシーを再検証します。

```bash
kubectl -n production describe pod -l app.kubernetes.io/name=profile-api
```

## 稼働検証ログ

Argo CD CLIおよび`kubectl`を用いた同期状態とローリングアップデート完了時の検証プロトコルログです。

```text
$ argocd app get profile-api-production
Name:               argocd/profile-api-production
Server:             https://kubernetes.default.svc
Namespace:          production
URL:                https://argocd.internal.net/applications/profile-api-production
Repo:               https://github.com/internal-corp/gitops-manifests.git
Target:             main
Path:               apps/profile-api/envs/production
Sync Window:        Sync Allowed
Sync Status:        Synced to main (e4f5a6b)
Health Status:      Healthy

GROUP  KIND        NAMESPACE   NAME                 STATUS  HEALTH   HOOK  MESSAGE
apps   Deployment  production  profile-api-service  Synced  Healthy        deployment.apps/profile-api-service configured
       Service     production  profile-api-service  Synced  Healthy        service/profile-api-service unchanged

$ kubectl -n production rollout status deployment/profile-api-service
Waiting for deployment "profile-api-service" rollout to finish: 1 out of 3 new replicas have been updated...
Waiting for deployment "profile-api-service" rollout to finish: 2 out of 3 new replicas have been updated...
Waiting for deployment "profile-api-service" rollout to finish: 1 old replicas are pending termination...
Waiting for deployment "profile-api-service" rollout to finish: 1 old replicas are pending termination...
deployment "profile-api-service" successfully rolled out

$ kubectl -n production get pods -l app.kubernetes.io/name=profile-api -o wide
NAME                                   READY   STATUS    RESTARTS   AGE   IP            NODE
profile-api-service-78f9c8d57-b2x91   1/1     Running   0          92s   10.0.12.44    ip-10-0-12-10.ap-northeast-1.compute.internal
profile-api-service-78f9c8d57-m4z7q   1/1     Running   0          71s   10.0.13.102   ip-10-0-13-11.ap-northeast-1.compute.internal
profile-api-service-78f9c8d57-k8w2c   1/1     Running   0          50s   10.0.11.89    ip-10-0-11-12.ap-northeast-1.compute.internal
```

## Operational Notes

* <b>設定リポジトリの分離</b>: アプリケーションコードとKubernetes構成定義を物理的に別リポジトリとすることで、CI権限とクラスタ反映権限の最小化を担保できます。
* <b>タグの一意性担保</b>: コンテナイメージタグをGitコミットSHAと完全に一元化することで、Argo CDによる差分検知を正常に機能させ、障害発生時のコミット単位のロールバックを可能にします。
* <b>手動同期の併用</b>: 本番運用環境においては、`OutOfSync`検知後の同期トリガーを手動実行またはメンテナンスタスクに限定することで、意図しないタイミングでのローリングアップデート開始を抑止できます。