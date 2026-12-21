---
slug: "container-security-scanning-cicd-automation"
date: 2026-05-30T10:33:07+09:00
draft: false
image: ""
categories: ["DevOps Logistics"]
author: "K-Life Hack"
title: "Distinguish a clean image scan from a failed CI scan"
description: "Record the image digest, vulnerability database timestamp and exit policy. A missing report is not evidence of zero findings."
tags: ["Docker", "CI", "JSON"]
lastmod: 2026-12-21T15:00:00+09:00
aliases: ["/tags/container-security/", "/tags/container-security/page/1/", "/tags/trivy/", "/tags/trivy/page/1/", "/tags/cicd-pipeline/", "/tags/cicd-pipeline/page/1/"]
---

An empty findings panel can mean the scan completed or the report was never produced. A CI gate needs a third state for incomplete evidence.

## Define the exit contract

Set `IMAGE` to an approved test image pinned by digest. This Bash example selects the vulnerability scanner only and reserves 42 for matching findings. A fresh directory prevents an earlier report from being reused. The reader uses jq.

```bash
set -eu
: "${IMAGE:?set IMAGE to a test image pinned by digest}"
work=$(mktemp -d)
report="$work/report.json"
echo "report path: $report"
rc=0
trivy image --scanners vuln --severity HIGH,CRITICAL \
  --format json --output "$report" --exit-code 42 "$IMAGE" || rc=$?
case "$rc" in
  0|42) ;;
  *) echo "scan error ($rc)" >&2; exit 2 ;;
esac
count=$(jq -er '
  .Results | select(type == "array" and length > 0)
  | [ .[] | .Vulnerabilities[]? ] | length
' "$report") || { echo "no usable targets" >&2; exit 2; }
if [ "$rc" = 0 ] && [ "$count" = 0 ]; then
  echo "no matching findings"
elif [ "$rc" = 42 ] && [ "$count" -gt 0 ]; then
  echo "blocked: $count"
  exit 42
else
  echo "inconsistent result" >&2
  exit 2
fi
```

## Test the decision separately

We exercised the branch logic with synthetic return codes and JSON fixtures using jq 1.7. The table describes a shell test, not results from a real image scan.

| Simulated scanner exit | Report | Job exit |
| --- | --- | --- |
| 0 | One target, no matches | 0 |
| 42 | One target, one finding | 42 |
| 1 | A valid-looking report | 2 |
| 0 | Empty `Results` array | 2 |
| 0 | One target, one finding | 2 |

This policy sends zero targets for review. An image with no installed packages might legitimately produce that outcome. Document any exceptions separately. The short check does not validate the entire JSON schema or prove coverage.

## Keep the evidence

Retain the scanner version, database timestamp, digest and original exit code even on a failed job. Restrict report access and manage retention in CI. A zero means only that the chosen scope and severity filter yielded no matches.

## References and next steps

- [Trivy · Exit code](https://trivy.dev/latest/docs/configuration/others/)
- [Trivy · JSON reports](https://trivy.dev/docs/latest/configuration/reporting/)
- [Docker pulled a new image but the old page remains](/en/p/docker-image-orchestration-and-persistence/)
