---
slug: "airgap-gitlab-ci-harbor-pipeline"
date: 2026-11-13T11:32:58+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Where an offline GitLab pipeline stops pulling from Harbor"
description: "A failure before the script starts implicates the job image. A failure at FROM implicates the builder. Check credentials and CA trust at the component performing each pull."
tags: ["GitLab-CI", "CI"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/kubespray/", "/tags/kubespray/page/1/", "/tags/harbor/", "/tags/harbor/page/1/"]
---

When a Harbor pull fails, first establish whether a shell started at all. The GitLab Docker executor needs the job image to create the container that will eventually run the script.

## Isolate one image pull

Use a trusted test runner in a separate project without inherited services or setup steps. Substitute your own registry, image and runner tag. Choose a small image known to start a shell and verify that the runner permits the `always` policy.

```yaml
pull_probe:
  image:
    name: harbor.example.org/ci/shell:probe
    pull_policy: always
  tags: [harbor-test]
  variables:
    GIT_STRATEGY: none
  script:
    - echo "job shell reached"
```

## Read the first failure in context

| Last observation | Check first |
| --- | --- |
| Still pending | Runner eligibility and tags. The pull has not started |
| Immediately after `Pulling docker image` | The exact image name. A helper image may be failing instead of the job image |
| `x509` | Registry hostname and CA trust on the daemon making the pull |
| `unauthorized` | Credentials available at pull time and read access to that project |
| A separate build fails after `job shell reached` | The Dockerfile base image and the builder’s DNS, certificate trust and credentials |

A login in `before_script` cannot fix the initial job image pull because that shell does not exist yet. In a disconnected network account for the helper image registry as well. Keep certificate verification enabled and credentials out of logs.

## If the probe passes and the original fails

The probe skipped source checkout and built nothing. Match the runner, image digest and pull policy first. Then restore services, checkout and build one at a time to locate the first failing dependency.

## References and next steps

- [GitLab · Docker images in jobs](https://docs.gitlab.com/ci/docker/using_docker_images/)
- [GitLab Runner · Docker executor](https://docs.gitlab.com/runner/executors/docker/)
- [Conflicting Docker endpoints in a GitLab runner](/en/p/gitlab-ci-dind-dood-architecture-conflict/)
