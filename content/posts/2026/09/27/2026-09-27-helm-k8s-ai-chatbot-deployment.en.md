---
title: "Review a Helm chart for a chatbot before a staging rollout"
slug: "helm-k8s-ai-chatbot-deployment"
date: 2026-09-27T10:08:25+09:00
draft: false
lastmod: 2026-12-19T06:00:00+09:00
image: ""
description: "Check service selectors, TLS references and credential rotation using synthetic inputs."
categories: ["DevOps Logistics"]
tags: ["kubernetes", "helm3", "argocd", "ingress-nginx", "deployment"]
author: "K-Life Hack"
---

A chart can render successfully while its Service points to no pods. Check the generated resources together before connecting any external system. Use synthetic records throughout this walkthrough.

This article describes packaging and abstraction methods using Helm v3 for a healthcare AI chatbot (<code>ai-chatbot</code>), an in-memory token-sharing architecture, and configuration specifications for GitOps continuous deployment using ArgoCD.



## System Architecture and Topology Structure

The target workload communicates with an internal EMR endpoint (<code>https://emr.myhospital.co.kr/api</code>) inside the cluster and an external OpenAI API engine. This configuration separates the infrastructure tiers, declaratively controlling the Ingress responsible for TLS termination, the Service (ClusterIP) for intra-cluster routing, and the underlying Pod replicas using Helm.



```
ai-chatbot/
├── Chart.yaml             # Chart metadata and semantic versioning definitions
├── values.yaml            # Default variables and runtime parameters
└── templates/             # Kubernetes manifest templates
    ├── deployment.yaml    # Pod orchestration control
    ├── service.yaml       # Layer 4 internal network abstraction (ClusterIP)
    ├── ingress.yaml       # Layer 7 external routing and TLS termination configuration
    └── configmap.yaml     # External API configuration and system prompt definitions
```

## Core Template Design Specifications

### 1. Metadata Definition (`Chart.yaml`)

To guarantee compatibility with Helm 3, specify <code>apiVersion: v2</code> and configure semantic versioning for the application.



```yaml
apiVersion: v2
name: ai-chatbot
description: Helm chart for hospital AI chatbot
type: application
version: 0.1.0
appVersion: "1.0.0"
```

### 2. Environment Variables and Resource Definitions (`values.yaml`)

To simplify parameter changes based on the execution environment, CPU/memory requirements, replica counts, and Ingress hostnames are managed centrally in <code>values.yaml</code>.



```yaml
replicaCount: 2

image:
  repository: myregistry/ai-chatbot
  tag: latest
  pullPolicy: IfNotPresent

service:
  type: ClusterIP
  port: 80

ingress:
  enabled: true
  hostname: chatbot.myhospital.co.kr
  tls: true

resources:
  limits:
    cpu: "500m"
    memory: "512Mi"
  requests:
    cpu: "250m"
    memory: "256Mi"

env:
  EMR_API_URL: "https://emr.myhospital.co.kr/api"
  CHATBOT_LANG: "ko"
```

### 3. Workload Control Definition (`templates/deployment.yaml`)

Performs resource limiting and dynamic insertion of environment variables. Correctly apply the Helm template function <code>nindent</code> to prevent corruption of YAML indentation.



```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ .Release.Name }}-chatbot
spec:
  replicas: {{ .Values.replicaCount }}
  selector:
    matchLabels:
      app: ai-chatbot
  template:
    metadata:
      labels:
        app: ai-chatbot
    spec:
      containers:
        - name: chatbot
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag }}"
          imagePullPolicy: {{ .Values.image.pullPolicy }}
          ports:
            - containerPort: 3000
          env:
            - name: EMR_API_URL
              value: {{ .Values.env.EMR_API_URL | quote }}
            - name: CHATBOT_LANG
              value: {{ .Values.env.CHATBOT_LANG | quote }}
          resources:
            {{- toYaml .Values.resources | nindent 12 }}
```

### 4. Internal Services and Ingress Exposure (`templates/service.yaml`, `templates/ingress.yaml`)

Traffic is forwarded from port 80 to container port 3000 using <code>service.yaml</code>, while SSL redirection and TLS termination via the NGINX Ingress Controller are applied using <code>ingress.yaml</code>.



```yaml
apiVersion: v1
kind: Service
metadata:
  name: {{ .Release.Name }}-chatbot
spec:
  type: {{ .Values.service.type }}
  selector:
    app: ai-chatbot
  ports:
    - protocol: TCP
      port: {{ .Values.service.port }}
      targetPort: 3000

```

```yaml

{{- if .Values.ingress.enabled }}
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
name: {{ .Release.Name }}-chatbot
annotations:
nginx.ingress.kubernetes.io/ssl-redirect: "true"
spec:
rules:
- host: {{ .Values.ingress.hostname }}
http:
paths:
- path: /
pathType: Prefix
backend:
service:
name: {{ .Release.Name }}-chatbot
port:
number: {{ .Values.service.port }}
{{- if .Values.ingress.tls }}
tls:
- hosts:
- {{ .Values.ingress.hostname }}
secretName: chatbot-tls
{{- end }}
{{- end }}

```

## Review the rendered workload

Use synthetic inputs for testing. Keep patient data, access tokens and connection strings out of chart values, sample prompts and build logs.

```sh
helm lint .
helm template review . --namespace staging > rendered.yaml
```

Use a private scratch directory and example values. Compare service selectors against pod labels and verify the target port matches the process listener. Template rendering cannot tell you whether a referenced TLS secret exists in the target namespace.

## Test failure paths in staging

- For a rejected token, check expiry and audience without printing the credential. If a sidecar rotates a file, verify that the application rereads it.
- For a permission error, compare the writer and reader identities with the mounted volume permissions. Give the reader only the access it needs.
- For a failed rollout, compare the rendered image reference with the running pod. Check readiness before moving traffic.

[Helm debugging guide](https://helm.sh/docs/chart_template_guide/debugging/)
