---
title: "Implementation Architecture of GitOps Sync Control Using Argo CD and Helm in Amazon EKS Environments"
slug: "eks-argo-cd-helm-gitops-reconciliation"
date: 2026-12-05T10:06:36+09:00
draft: false
lastmod: 2026-12-19T07:35:00+09:00
image: ""
description: "Design notes on GitOps operations using Argo CD and Helm in an Amazon EKS environment. Explains mechanisms to prevent sync failures caused by mutable tags and diff detection control linked to commit hashes."
categories: ["DevOps Logistics"]
tags: ["argocd", "helm", "eks", "kubectl", "gitops"]
author: "K-Life Hack"
---

As the scale of Kubernetes cluster operations expands alongside microservices adoption, manual `kubectl apply` and direct deployments from CI pipelines lead to configuration drift and loss of traceability. To prevent discrepancies between the live operational state of the cluster (Live State) and the configuration definitions (Desired State) and to eliminate misconfigurations resulting from human intervention, adopting a GitOps pipeline that declaratively synchronizes the cluster using a Git repository as the Single Source of Truth is essential. Particularly in environments combining manifest standardization via Helm charts with continuous diff detection via Argo CD, container image tag management and sync lifecycle design directly impact delivery reliability.



## Separation Architecture of the Deployment Lifecycle

In the GitOps approach, the application repository managing business logic is strictly separated from the GitOps configuration repository managing the deployment configurations of Kubernetes resources. By preventing the CI process from holding permissions to communicate directly with the EKS cluster, the risk of direct cluster modifications is eliminated.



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

1. <b>Integration into the Mainline</b>: Application code changes are reviewed via Pull Requests and merged into the `main` branch.
2. <b>Build and Registry Registration</b>: The CI pipeline (GitHub Actions, GitLab CI, etc.) builds the container image, tags it with the commit SHA, and pushes it to Amazon ECR.
3. <b>Configuration Value Update in the GitOps Repository</b>: The CI pipeline checks out the GitOps repository, updates `image.tag` within the target service's Helm value definition (`values.yaml`) to the generated commit SHA, and commits the change.
4. <b>Drift Detection</b>: Argo CD detects changes in the GitOps repository, identifies the diff against the actual resources on the cluster, and transitions to the `OutOfSync` status.
5. <b>Application to Cluster</b>: Based on manual approval by an operator or a defined sync policy, Argo CD applies the manifests via the Kubernetes API.

## Helm Template Design and Diff Detection Mechanism

In a microservices architecture, the fundamental structure of Deployment, Service, Ingress, etc., is standardized, and only per-service variations are injected as parameters.



### Common Template Definition

The base Helm template (`templates/deployment.yaml`) is abstracted as follows:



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

### Environment-Specific Diff Definition via values.yaml

Specific tags and resource constraints are specified in `values.yaml` placed in environment-specific repositories or directories.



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

## Failure Characteristics of Mutable Tag Operations and Immutable Control

When mutable tags such as `latest` or fixed branch names are used for container image tags, the GitOps synchronization control loop breaks down.


Argo CD's drift detection algorithm relies on evaluating the difference between the desired manifest string generated from the Git repository and the resource definition held by the cluster's API Server.



$$\Delta = \text{Desired State (Git)} - \text{Live State (EKS)}$$

Even if the content of the `latest` tag is overwritten with a new binary in the container registry, as long as `image.tag` in the GitOps repository remains `latest`, no textual diff exists. Argo CD evaluates the cluster state as `Synced` and `Healthy`, resulting in an issue where outdated container images continue running on the EKS cluster.


To eliminate this problem, tagging with a unique Git commit SHA in the CI pipeline and directly updating the value in Git ensures that the state transition is reliably communicated to Argo CD.



```
[Initial State]
  ECR Tag: profile-api:a1b2c3d
  Git Definition: image.tag = "a1b2c3d"
  Sync Status: Synced (Live == Desired)

[New Commit Merge (e4f5a6b)]
  CI Process: Push profile-api:e4f5a6b to ECR
  CI Process: Commit update of image.tag to "e4f5a6b" in GitOps repository

[Argo CD Evaluation]
  Live State:    image: profile-api:a1b2c3d
  Desired State: image: profile-api:e4f5a6b
  Sync Status:   OutOfSync (Diff detected)
```

When synchronization is triggered, the Kubernetes Deployment Controller starts new Pods incrementally and safely drives the rolling update, terminating old Pods only after confirming that Readiness Probes succeed.



## Troubleshooting

Common configuration discrepancies and resolution procedures in GitOps integration are outlined below.



### 1. Repository Authentication Error and Sync Halt

* <b>Symptom</b>: The Argo CD application status becomes `ComparisonError`, and logs such as `Failed to load target state: rpc error: code = Unknown desc = repository not found` are output.
* <b>Cause</b>: The Argo CD Repo Server running inside the EKS cluster cannot connect to the Git host due to an expired access token or SSH Deploy Key for the private GitOps repository, or due to network constraints (Security Group, NAT Gateway connectivity issues).
* <b>Resolution Procedure</b>: Verify the validity of the credentials stored as Secrets and validate the network path of the Argo CD controller.

```bash
kubectl -n argocd get secrets -l argocd.argoproj.io/secret-type=repository
kubectl -n argocd logs deployment/argocd-repo-server -c argocd-repo-server --tail=50
```

### 2. ImagePullBackOff Due to Insufficient ECR Permissions

* <b>Symptom</b>: Manifest synchronization succeeds, but newly created Pods halt in `ImagePullBackOff` or `ErrImagePull`.
* <b>Cause</b>: The IAM role of the EKS worker nodes or the IRSA (IAM Roles for Service Accounts) lacks read permissions for ECR, such as `ecr:GetDownloadUrlForLayer` and `ecr:BatchGetImage`.
* <b>Resolution Procedure</b>: Re-verify the IAM role of the target node group or the IAM policy associated with the ServiceAccount in the target Namespace.

```bash
kubectl -n production describe pod -l app.kubernetes.io/name=profile-api
```

## Verification Logs

Verification protocol logs of the synchronization status and rolling update completion using the Argo CD CLI and `kubectl`.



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

* <b>Separation of Configuration Repositories</b>: By physically separating the application code and Kubernetes configuration definitions into distinct repositories, the principle of least privilege can be enforced for CI permissions and cluster update permissions.
* <b>Ensuring Tag Immutability</b>: Fully standardizing container image tags with Git commit SHAs enables Argo CD diff detection to function correctly and facilitates commit-level rollbacks in the event of an incident.
* <b>Combining with Manual Sync</b>: In production environments, restricting the synchronization trigger after `OutOfSync` detection to manual execution or maintenance windows prevents rolling updates from initiating at unintended times.