---
title: "DevSecOps in practice: the series"
description: "Twenty-nine chapters on bringing security inside the development lifecycle, not after it. From shift-left culture to the supply chain, from CI/CD pipelines to the Kubernetes runtime: a roadmap for building secure software without stopping delivery."
slug: "devsecops-la-serie"
date: 2026-03-10T09:00:00+02:00
lastmod: 2026-03-10T09:00:00+02:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - CI/CD
    - Supply Chain
keywords:
    - DevSecOps
    - shift left
    - secure SDLC
    - pipeline sicura
    - serie
image: "cover-en.jpg"
weight: 2
toc: true
links:
  - title: "OWASP DevSecOps Guideline"
    description: "The OWASP guide to integrating security into the DevOps lifecycle."
    website: https://owasp.org/www-project-devsecops-guideline/
  - title: "NIST SSDF (SP 800-218)"
    description: "NIST's Secure Software Development Framework."
    website: https://csrc.nist.gov/pubs/sp/800/218/final
---

## Why this series

For years, security showed up at the end: an audit right before release, a list of vulnerabilities to
fix *after* the code was already written, a gate that slowed delivery down without making it safer.
**DevSecOps** flips that order: security enters every stage of the lifecycle, automated, measured, and
treated as everyone's responsibility rather than the job of a separate team at the end of the chain.

This series is a practical path in **29 chapters**. It is not a shopping list of tools, but a way of
thinking: every check as early as possible (*shift left*), every artifact verifiable, every risk
decision explicit. Tools change every two years; principles do not.

## How it is organized

```mermaid
flowchart LR
    C[Culture<br/>shift-left] --> D[Design<br/>threat model]
    D --> B[Build<br/>SAST/SCA/secrets]
    B --> A[Artifacts<br/>SBOM/signing/SLSA]
    A --> P[Deploy<br/>pipeline/IaC/policy]
    P --> R[Runtime<br/>K8s/admission/Falco]
    R --> O[Operate<br/>vuln mgmt/IR/metrics]
    O --> C
    style C fill:#fde2e4,stroke:#e63946
    style R fill:#e8f0fe,stroke:#4361ee
```

The thread follows the journey of code: it starts from a secure **culture** and **design**, gets
**built** with automated checks, packaged into verifiable **artifacts**, shipped to production by a
governed **pipeline**, defended at **runtime**, and **operated** with metrics and incident response.
Then it starts over: DevSecOps is a loop, not a line.

## The chapters

1. **Foundations**: What DevSecOps is, the Secure SDLC, threat modeling in the lifecycle, secrets
   management.
2. **Build**: SAST, SCA and dependencies, DAST, IAST/RASP, fuzzing: catching flaws while you write.
3. **Supply chain**: SBOM, SLSA, artifact signing: trusting only what you can verify.
4. **Pipeline and deploy**: CI/CD security, IaC security, policy as code in the pipeline.
5. **Runtime**: Container image security, Kubernetes hardening, admission control, runtime security,
   workload secrets and identity.
6. **Operate**: Patch management, security gates, vulnerability management, logging and detection,
   incident response, compliance as code, metrics and culture.

## Who this is for

For developers who want to understand where security touches their work; for engineers who run
pipelines and clusters and need to make them defensible; for team leads who want to measure risk
instead of absorbing it. We assume you know the basics of Git, containers, and CI/CD; everything else
we build together.

DevSecOps does not slow delivery down; it makes it *repeatable*. A secure, automated release is faster
than a manual audit done in a panic the night before. Let's start with the why, in the first chapter.
