---
slug: "rhel8-haproxy-offline-dnf-repository-deployment"
date: 2026-09-01T10:17:30+09:00
draft: false
image: ""
categories: ["Linux System Admin"]
author: "K-Life Hack"
title: "Find missing RPMs before an offline HAProxy installation"
description: "An RPM bundle prepared online can fail on an isolated host. The difference may be dependencies already present on the download machine."
tags: ["HAProxy", "Linux", "Configuration"]
aliases: ["/p/airgapped-kubespray-rpm-repository-setup/", "/tags/dnf/", "/tags/dnf/page/1/", "/tags/rpm/", "/tags/rpm/page/1/"]
lastmod: 2026-12-19T18:15:00+09:00
---

An RPM bundle prepared online can fail on an isolated host. The difference may be dependencies already present on the download machine.

## Use a representative offline test host

Match OS release and architecture. Verify trusted distribution keys beforehand and place only the intended bundle in rpms.

```bash
rpm -E '%{_arch}'
rpm -K ./rpms/*.rpm
dnf --disablerepo='*' --assumeno install ./rpms/*.rpm
```

## Distinguish a declined transaction from failed resolution

If verification fails, check the source and key. Keep signature checking enabled.

The last command declines the proposed transaction. Read whether DNF reports missing dependencies or reaches a transaction summary instead of relying on the exit status alone.

On the preparation host, combine the download plugin’s --resolve and --alldeps to include installed dependencies. A Kubespray deployment needs a separate image inventory too.

Further reading · [dnf-plugins-core.readthedocs.io](https://dnf-plugins-core.readthedocs.io/en/latest/download.html)

Related guide · [Where an offline GitLab pipeline stops pulling from Harbor](/en/p/airgap-gitlab-ci-harbor-pipeline/)
