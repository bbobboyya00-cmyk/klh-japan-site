---
slug: "terraform-s3-backend-gha-optimization"
date: 2026-07-13T10:13:56+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Why terraform init rejects variables in the S3 backend"
description: "Check the backend block before changing variable values. Record the bucket and state key for each environment to avoid working against a different state file."
tags: ["GitHub-Actions", "AWS", "CI", "Configuration"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/terraform/", "/tags/terraform/page/1/", "/tags/s3-backend/", "/tags/s3-backend/page/1/"]
---

When `terraform init` reports `Variables not allowed` at `var.bucket` inside an S3 backend, inspect how the backend receives its inputs. The normal variable file supplied to a plan cannot populate that block.

## Split the declaration and settings

Start in a clean test directory. Declare the backend type in the first file. Put the attributes directly in the second. Keep this exercise away from workspaces with production state.

```hcl
# backend.tf
terraform {
  backend "s3" {}
}
```

```hcl
# lab.s3.tfbackend
bucket = "replace-with-your-lab-bucket"
key    = "sandbox/service-a/terraform.tfstate"
region = "ap-northeast-2"
```

Substitute a bucket you control, an unused test key and the actual region. Supply credentials through the approved environment mechanism. Keep keys out of the file and command line.

Run `terraform init -backend-config=lab.s3.tfbackend`. Initialization combines the settings with the backend declaration. A second wrapping Terraform block in the settings file would introduce an unexpected level.

## Read the next message

| Observation | Check |
| --- | --- |
| `Variables not allowed` | Remaining expressions in other .tf files and the current directory |
| `AccessDenied` | Effective identity and access to the bucket and key |
| A backend change or migration prompt | Reused working directory or existing state |

Stop at a migration prompt until the owner has verified both the old and intended locations. Successful initialization alone cannot confirm the expected state contents. Local Terraform metadata and saved plans can include backend details. Keep them out of shared logs.

## References and next steps

- [Terraform · Partial configuration](https://developer.hashicorp.com/terraform/language/backend#partial-configuration)
- [Terraform · S3](https://developer.hashicorp.com/terraform/language/backend/s3)
- [A GitHub Actions test disappeared after a merge](/en/p/github-actions-ci-pipeline-diagnostics-merge-resolution/)
