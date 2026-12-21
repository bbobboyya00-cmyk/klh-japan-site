---
slug: "k8s-config-persistence-strategy"
date: 2026-07-15T10:11:41+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Which configuration and data survive pod replacement?"
description: "Trace one configuration value and one written file to their sources outside the pod. Distinguish configuration delivery from storage for application writes."
tags: ["Kubernetes", "Storage", "Configuration"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/configmap/", "/tags/configmap/page/1/", "/tags/pvc/", "/tags/pvc/page/1/"]
---

Trace one configuration value and one written file to their sources outside the pod. Distinguish configuration delivery from storage for application writes.

> Logs and figures below illustrate how to interpret the output. Values vary by environment.

## Decoupling Configuration Management: Introducing ConfigMap

The practice of including environment variables or configuration files that control application behavior within the container image (Baking) forces the creation of environment-specific images, significantly reducing the flexibility of the deployment pipeline. By utilizing ConfigMap, it becomes possible to keep images immutable while injecting configurations at runtime.

### Creating and Injecting ConfigMaps

Definition of a ConfigMap containing practical configuration data.

```bash
# Example of creating a ConfigMap from literals
kubectl create configmap app-config --from-literal=APP_ENV=production --from-literal=LOG_LEVEL=info
```

There are two primary methods for injecting a created ConfigMap into a Pod: "Environment Variables" and "Volume Mounts."

#### 1. Injection via Environment Variables

Suitable for simple key-value format configurations.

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

#### 2. Injection via Volume Mounts

Suitable for handling complex configuration files such as nginx.conf or application.yaml. The contents of the ConfigMap are expanded as files within a directory.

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

## Abstraction of Data Persistence: PV and PVC

For data that must be maintained beyond the Pod lifecycle, such as database storage or log output destinations, an abstraction layer using Persistent Volume (PV) and Persistent Volume Claim (PVC) is constructed.

<b>Persistent Volume (PV)</b>: The physical storage entity within the cluster. Provisioned by an administrator.

<b>Persistent Volume Claim (PVC)</b>: A storage request by a user. Specifies the required capacity and access modes (e.g., ReadWriteOnce).

This separation allows developers to utilize persistent storage through a standardized interface without being aware of the underlying storage infrastructure (NFS, cloud block storage, etc.).

## Workload Management and Self-healing

Pods with decoupled configuration and data achieve true availability when managed by controllers.

1. <b>Deployment</b>: Maintains the specified number of replicas and automates rolling updates and rollbacks.

2. <b>ReplicaSet</b>: Monitors the health of Pods and provides a self-healing mechanism that immediately recreates Pods that terminate abnormally.

3. <b>DaemonSet</b>: Guarantees the placement of Pods that should run uniformly on all nodes, such as log collection agents or monitoring tools.

## Troubleshooting
Typical challenges and solutions encountered in production environments.

<b>Propagation Delay of ConfigMap Updates</b>: Configurations injected as environment variables are not updated without a Pod restart. In the case of volume mounts, updates occur according to the Kubelet sync cycle (default approx. 1 minute), but logic to watch for file changes is required on the application side.

<b>PVC Binding Failure</b>: If a PVC remains in a Pending state, verify whether the requested accessModes or storageClassName match an existing PV or StorageClass.

<b>Permission Errors</b>: Non-root users within a container may lack write permissions for volume-mounted directories. This can be resolved by setting the fsGroup in the securityContext.

## Example output
Standard verification commands for confirming consistency after deployment.

```text
# Verify ConfigMap data integrity
$ kubectl describe configmap app-config

# Verify environment variable injection inside the container
$ kubectl exec -it backend-api -- env | grep APP_
APP_ENVIRONMENT=production

# Check volume mount status
$ kubectl exec -it web-server -- ls -l /etc/config
total 0
lrwxrwxrwx 1 root root 14 Jul 15 10:00 APP_ENV -> ..data/APP_ENV

# Check PVC binding status
$ kubectl get pvc
NAME         STATUS   VOLUME                                     CAPACITY   ACCESS MODES   STORAGECLASS   AGE
data-claim   Bound    pvc-550e8400-e29b-41d4-a716-446655440000   10Gi       RWO            standard       5m
```

## Further reading

- [kubernetes.io](https://kubernetes.io/docs/concepts/storage/persistent-volumes/)
- [Same StatefulSet pod name, different data](/en/p/k8s-statefulset-architecture-storage/)
