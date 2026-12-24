---
title: "Infrastructure as Code security"
description: "If infrastructure is born from code, its mistakes are born from code too, and they repeat identically in every environment. Scanners such as Checkov and tfsec find the public bucket and the open security group in your Terraform before deployment. Static IaC scanning and safe handling of state."
slug: "iac-security"
date: 2026-06-16T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - IaC
    - Terraform
keywords:
    - IaC security
    - Terraform
    - Checkov
    - tfsec
    - misconfiguration
image: "cover-en.jpg"
toc: true
links:
  - title: "Checkov"
    description: "Static scanner for Terraform, CloudFormation, Kubernetes and more."
    website: https://www.checkov.io/
  - title: "CIS Benchmarks"
    description: "Secure reference configurations for cloud and systems."
    website: https://www.cisecurity.org/cis-benchmarks
---

## Why it matters

The [pipeline]({{< relref "post/sicurezza-pipeline-ci-cd" >}}) doesn't only build applications: it also
builds the **infrastructure**, now defined as code: Terraform, CloudFormation, Pulumi, Kubernetes
manifests. That's great news for security: if infrastructure is code, we can analyse it as code, *before*
deployment. It's also a new risk: a mistake in a reused module is replicated identically in every
environment, turning a single slip into a systemic hole.

## The mistake multiplies

```mermaid
flowchart TD
    M["modulo-storage.tf<br/>(acl = public-read)"] --> A[Dev environment]
    M --> B[Staging environment]
    M --> C[Prod environment]
    A --> X1[Public bucket]
    B --> X2[Public bucket]
    C --> X3[Public bucket<br/>with real data]
    style X3 fill:#fde2e4,stroke:#e63946
```

A bucket made public in a shared module becomes *three* public buckets. The good side is symmetrical:
fixing the module and re-running the scanner secures every environment in one go. IaC amplifies both
mistakes and fixes.

## What IaC scanning finds

Static scanners (Checkov, KICS, Trivy, which has absorbed tfsec) apply hundreds of rules, often aligned
with the **CIS Benchmarks**, looking for the most common dangerous configurations:

```hcl {hl_lines=[3,4]}
resource "aws_s3_bucket_public_access_block" "ex" {
  bucket                  = aws_s3_bucket.ex.id
  block_public_acls       = false   # ← the scanner flags it: public access possible
  restrict_public_buckets = false   # ← same here
}
```

Typical flaws: public storage, security groups with `0.0.0.0/0` on management ports, encryption at rest
turned off, logging disabled, over-broad IAM roles, missing tags. These are *misconfigurations*, not code
bugs: SAST doesn't see them, because the "code" here describes infrastructure, not logic.

## Where to put it

Like SAST, IaC scanning works best early and incrementally:

- **Pre-commit / IDE**: immediate feedback while writing the Terraform.
- **Pull request**: a gate that blocks *new* high risk, with a baseline for existing debt.
- **Pre-apply in the pipeline**: the last check before touching real infrastructure, ideally on the *plan*
  too (`terraform plan`), to see the concrete effect and not just the source.

## The often forgotten problem: state

Terraform's **state** file often contains sensitive data in plain text: generated passwords, keys,
outputs. Treat it like a secret: encrypted remote backend, restricted access, never committed to the
repository. It's the least showy and most common IaC mistake, because it isn't about a resource but about
the *very mechanism* that manages them.

## The limit: static analysis doesn't see reality

IaC scanning sees what the code *declares*, not what actually exists in the cloud. Manual changes (the
infamous "click in the console") create **drift**: reality diverges from the code, and the scanner, which
only reads the code, doesn't notice. You need runtime checks on the cloud (CSPM) and the discipline of
never changing infrastructure outside IaC. "What counts as dangerous when declared" can, however, be
expressed as a general rule, and that opens the topic of the next chapter: policy as code.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if the IaC scanner doesn't see drift and manual changes, can I trust that a "clean plan" means secure infrastructure?</summary>
<p>No, and confusing the two is one of the most common security illusions with IaC. A scanner that passes
on your Terraform proves one precise and limited thing: that <em>what the code describes</em> doesn't
contain the misconfigurations its rules know about. It doesn't prove that the <em>real</em> infrastructure
is in that state, for three reasons. First, drift: someone opens the cloud console and edits a security
group by hand to "quickly unblock" an incident, and never brings it back into the code; your Terraform
stays clean, the cloud doesn't, and the next apply might not even touch that resource. Second, coverage:
almost no infrastructure is 100% managed by IaC. There are resources created before adoption, other teams'
resources, things done by hand "temporarily" three years ago; everything that isn't in the code is
invisible to the scanner by definition. Third, the rules have blind spots: the scanner finds the
misconfigurations it knows, not wrong authorisation logic or an unusual combination of resources that
creates an attack path no single rule anticipates. The right answer is to use two complementary lenses:
static IaC scanning as a <em>preventive</em> check on the code before deployment (cheap, early, stops the
mistake before it exists), and a <em>runtime</em> check on the real cloud, a CSPM that queries the
provider's APIs and compares the actual state with the policies, as a net that catches drift, resources
outside IaC and deviations. Plus the organisational discipline of forbidding manual changes and putting
every change through IaC, so drift tends to zero. A clean plan is a necessary condition, not a sufficient
one: it tells you that you're not <em>introducing</em> a known problem, not that you don't already have
one in production.</p>
</details>
{{< /rawhtml >}}

## Conclusion

IaC makes infrastructure analysable before deployment: scanners find public buckets, open security groups
and missing encryption, and one fix to a module secures every environment. But static analysis doesn't see
drift, and the built-in rules don't know *your* policies. To express and enforce custom rules, in the
pipeline and in the cluster, you need a general policy engine. That's policy as code, the next chapter.
