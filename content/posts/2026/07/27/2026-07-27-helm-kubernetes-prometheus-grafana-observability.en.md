---
title: "Find a missing Grafana dashboard after a Helm installation"
slug: "helm-kubernetes-prometheus-grafana-observability"
date: 2026-07-27T10:09:05+09:00
draft: false
lastmod: 2026-12-19T06:00:00+09:00
image: ""
description: "Check the release namespace, Service endpoints, port forwarding and Prometheus targets in order."
categories: ["DevOps Logistics"]
tags: ["helm", "kubernetes", "prometheus", "grafana", "kubectl"]
author: "K-Life Hack"
---

An installed monitoring release can still show an empty dashboard. Track one service from its release namespace through the selected pods to the local browser before editing panel queries.

## Helm Basic Structure and Operating Principles

Helm achieves dynamic manifest generation by separating the variable configuration file (<code>values.yaml</code>) from a template engine based on Go Template syntax. It manages the application lifecycle using package units called charts.



### Standard Chart Directory Structure

```text
<chart-name>/
├── Chart.yaml       # Chart metadata (name, version, API version, etc.)
├── values.yaml      # Default parameter values to be injected into templates
├── charts/          # Directory containing dependent subcharts
├── templates/       # Kubernetes manifests written as Go templates
└── .helmignore      # File patterns to exclude when packaging
```

### Installing the Helm 3 Binary

Install Helm 3 on the control node to set up the execution environment.



```bash
mkdir /root/helm &amp;&amp; cd /root/helm
curl -fssL -o get_helm.sh https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3
chmod +x get_helm.sh
./get_helm.sh
```

After installation completes, verify the version information.



```bash
helm version
```

Example execution log output:



```text
version.BuildInfo{Version:"v3.20.0", GitCommit:"b2e4314fa0f229a1de7b4c981273f61d69ee5a59", GitTreeState:"clean", GoVersion:"go1.25.6"}
```

## Repository Integration and NGINX Chart Parameter Customization

Fetch the chart from an external repository, modify parameters, and deploy it to a specific namespace.



```bash
helm repo add bitnami https://charts.bitnami.com/bitnami/
helm pull bitnami/nginx
tar zxvf nginx-22.5.5.tgz
mv nginx/ nginx-22.5.5/
cd nginx-22.5.5/
```

Edit <code>values.yaml</code> to change the replica count from the default value of 1 to 2.



```yaml
## @param replicaCount Number of NGINX replicas to deploy
##
replicaCount: 2
```

Create a dedicated namespace and execute the deployment from the chart in the local directory.



```bash
kubectl create ns nginx
helm install nginx . --namespace=nginx
```

Verify the deployment status and rendered manifests.



```bash
helm ls -n nginx
helm get manifest nginx -n nginx
```

## Integration of the Observability Stack (Prometheus / Grafana)

For stable Kubernetes cluster operations, metrics collection and visualization at both the node and container layers are essential. This setup integrates the following components:



* <b>Prometheus</b>: Time-series database (TSDB) and pull-based metrics collection engine
* <b>Grafana</b>: Dashboard that queries and visualizes data from Prometheus using PromQL
* <b>Alertmanager</b>: Routes notifications matching alert conditions to external systems
* <b>kube-state-metrics</b>: Listens to the API server and generates metrics about the state of Kubernetes objects
* <b>cAdvisor</b>: Embedded in Kubelet to extract per-container CPU and memory resource consumption
* <b>Node-Exporter</b>: Exposes hardware and kernel metrics at the host OS level

### Deploying kube-prometheus-stack

Deploy the entire stack at once using the official chart from Prometheus Community.



```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm install monitoring prometheus-community/kube-prometheus-stack --namespace monitoring --create-namespace
```

### Configuring Dashboard Access

Configure port forwarding for the Prometheus UI and Grafana Web UI.



```bash
# Prometheus UI port forwarding
kubectl port-forward svc/monitoring-kube-prometheus-prometheus 9090:9090 -n monitoring

# Retrieve Grafana admin password
kubectl get secret --namespace monitoring -l app.kubernetes.io/component=admin-secret -o jsonpath="{.items[0].data.admin-password}" | base64 --decode ; echo

# Grafana UI port forwarding
kubectl port-forward svc/monitoring-grafana 3000:80 -n monitoring
```

To apply custom configuration values (e.g., exposure via NodePort), create a <code>custom.yaml</code> for overrides and install with it.

## Check what Helm actually installed

```sh
helm list -A
kubectl get svc,pods -n monitoring
kubectl get endpointslices -n monitoring
```

Use the release namespace from the first command. If the chart is missing from the local search results, review `helm repo list` and refresh the repository index. If a service exists but its EndpointSlices have no ready destinations, compare the service selector with the pod labels before changing any port.

For a local inspection set SERVICE to the Grafana service name and PORT to its service port, then run:

```sh
kubectl -n monitoring port-forward "service/$SERVICE" "3000:$PORT"
```

Keep the listener on loopback. Open the local dashboard and check Prometheus targets before debugging panels. An empty dashboard with healthy targets may simply use a different job label or time range.
