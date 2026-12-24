---
title: "Cloud security in practice: the series"
description: "A 19-chapter series on cloud security, provider-agnostic but with concrete examples on AWS, Azure and GCP. From the shared responsibility model to IAM, encryption, networking, detection, posture, IaC, containers, serverless, multi-account and incident response. The ordered path to securing a cloud environment."
slug: "sicurezza-cloud-la-serie"
date: 2026-06-16T09:00:00+02:00
lastmod: 2026-06-16T09:00:00+02:00
weight: 2
categories:
    - Cloud
tags:
    - Cloud
    - Cloud Security
    - Roadmap
keywords:
    - sicurezza cloud
    - cloud security
    - AWS Azure GCP
    - roadmap cloud security
image: "cover-en.jpg"
toc: true
---

## Why this series

The cloud isn't "someone else's computer": it's a different operating model, with different security
primitives. Firewalls, identity, keys, logs and perimeter still exist, but they change shape,
and most cloud incidents don't come from sophisticated exploits but from **misconfigurations**:
a public bucket, an overly permissive role, a key left in clear, a log never
turned on. This series builds, chapter by chapter, the mental model for not making those
mistakes, and for recognising them when you inherit them.

The approach is **provider-agnostic**: the principles hold on AWS, Azure and GCP, and where needed I name the
concrete service of each. It isn't a "click here" tutorial: it's the *why* behind each control,
so you can adapt it to your environment.

## How to read it

The chapters are ordered as a path: each builds on the previous ones. We start with the shared
responsibility model (who protects what), then identity (the true perimeter of the cloud), then data,
network, visibility, posture and automation, up to incident response.

## The chapters

1. [The shared responsibility model]({{< relref "post/modello-responsabilita-condivisa" >}})
2. [IAM: identity and access]({{< relref "post/iam-identita-e-accessi" >}})
3. [The principle of least privilege]({{< relref "post/principio-minimo-privilegio" >}})
4. [Workload identity]({{< relref "post/identita-dei-workload" >}})
5. [Secrets management and KMS]({{< relref "post/gestione-segreti-e-kms" >}})
6. [Data encryption in the cloud]({{< relref "post/crittografia-dati-cloud" >}})
7. [Object storage security]({{< relref "post/sicurezza-storage-oggetti" >}})
8. [The virtual network: VPC and subnets]({{< relref "post/rete-virtuale-vpc" >}})
9. [Exposure and perimeter]({{< relref "post/esposizione-perimetro-cloud" >}})
10. [Segmentation and Zero Trust in the cloud]({{< relref "post/segmentazione-zero-trust-cloud" >}})
11. [Logging and audit trails]({{< relref "post/logging-e-audit-trail" >}})
12. [Threat detection in the cloud]({{< relref "post/threat-detection-cloud" >}})
13. [CSPM: security posture]({{< relref "post/cspm-postura-sicurezza" >}})
14. [Secure Infrastructure as Code and policy as code]({{< relref "post/iac-sicuro-policy-as-code" >}})
15. [Managed Kubernetes security]({{< relref "post/kubernetes-gestito-sicurezza" >}})
16. [Serverless security]({{< relref "post/serverless-security" >}})
17. [Multi-account and landing zones]({{< relref "post/multi-account-landing-zone" >}})
18. [Compliance and governance in the cloud]({{< relref "post/compliance-e-governance-cloud" >}})
19. [Incident response in the cloud]({{< relref "post/incident-response-cloud" >}})

## The common thread

```mermaid
flowchart LR
    R[Shared<br/>responsibility] --> I[Identity<br/>the new perimeter]
    I --> D[Data<br/>encryption and secrets]
    D --> N[Network<br/>VPC and perimeter]
    N --> V[Visibility<br/>logs and detection]
    V --> P[Posture<br/>CSPM and IaC]
    P --> IR[Incident<br/>response]
    style I fill:#fde2e4,stroke:#e63946
```

One thread runs through the whole series: in the cloud **identity is the perimeter**, and
**configuration is the battlefield**. Whoever understands these two facts has already avoided most
real incidents. We start with the first chapter: who is responsible for what.
