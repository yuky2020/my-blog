---
title: "Secure Infrastructure as Code and policy as code"
description: "If infrastructure is code, security shifts left: you can scan a configuration for flaws before it even exists, and enforce hard rules as code. IaC scanners, policy as code in the pipeline and the advantage of preventing misconfigurations instead of chasing them. Terraform, OPA and automated checks at deploy time."
slug: "iac-sicuro-policy-as-code"
date: 2026-09-22T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Cloud
tags:
    - Cloud
    - IaC
    - Policy as Code
keywords:
    - infrastructure as code
    - IaC security
    - policy as code
    - OPA Terraform
image: "cover-en.jpg"
toc: true
links:
  - title: "Open Policy Agent (OPA)"
    description: "General-purpose policy as code engine, used for IaC and Kubernetes."
    website: https://www.openpolicyagent.org/docs/latest/
  - title: "Terraform — Security best practices"
    description: "Writing and managing infrastructure as code securely."
    website: https://developer.hashicorp.com/terraform/docs
---

## Why it matters

[CSPM]({{< relref "post/cspm-postura-sicurezza" >}}) finds misconfigurations *after* they've been created,
in the best case minutes later, when the hole is already open. But if the infrastructure is **code**
(Terraform, CloudFormation, Bicep, Pulumi), there's a better opportunity: check it *before* it becomes
real. This is **shift-left** applied to infrastructure: move the security check as far upstream as
possible, where a flaw costs one line to change instead of an incident to handle.

## Two checks, one moment: the pipeline

```mermaid
flowchart LR
    DEV[Write IaC] --> PR[Pull request]
    PR --> SCAN[IaC scanner:<br/>looks for known flaws]
    PR --> POL[Policy as code:<br/>applies YOUR rules]
    SCAN --> G{All good?}
    POL --> G
    G -->|yes| APPLY[Deploy]
    G -->|no| BLOCK[Blocked: fix it]
    style G fill:#fde2e4,stroke:#e63946
```

In the pipeline, before applying the infrastructure, two automated checks:

- **IaC scanners** (Checkov, KICS, Trivy, which has absorbed tfsec): they look for *known* flaws in
  templates (a bucket without encryption, an open security group, missing logging) with a catalogue of
  ready-made rules.
- **Policy as code** (OPA/Rego, Sentinel): they enforce *your* rules, specific to your organisation: "no
  resource without an owner tag", "only these regions", "never public databases", "always encryption with
  a key we manage".

## Prevent instead of chase

The difference is not the tool but the *timing*. CSPM is the guard who finds the open door on his rounds;
policy as code is the lock that won't let you build a door without a key. A misconfiguration stopped in a
pull request never existed in production: zero exposure window, zero findings to work through, zero
possible incidents. It's the cheapest way to do security, because the cost of a flaw grows enormously as
it moves towards production.

```text {hl_lines=[1,4]}
Cost of fixing a flaw, by stage:
  in a pull request → one line, zero risk, seconds
  in production     → managed change, regression tests, exposure window
  after an incident → investigation, cleanup, notification, reputational damage
```

## The deal: guardrails, not locked gates

Policy as code works if it doesn't turn into an obstacle developers learn to get around. The right model
is **clear guardrails**: a few non-negotiable, well-justified rules (what must *never* happen), error
messages that explain *how* to fix things, and a tracked exception path for legitimate cases. Obscure
rules that block everything only produce frustration and shortcuts.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> not all infrastructure is managed as code, someone is always touching the console by hand. If policy as code only covers IaC, isn't it a defence with an enormous hole that makes it nearly useless?</summary>
<p>The hole exists but it doesn't make the defence useless. On the contrary, it's exactly why policy as
code and CSPM are complementary and should be used together, not as alternatives. Policy as code covers
the <em>correct</em> path, the one where infrastructure is born from reviewed and checked code; CSPM covers
everything else, including changes made by hand in the console. Think of two safety nets with different
meshes: policy as code stops the flaw from coming in through the front door (the pipeline), which is where
most changes go in a mature organisation; CSPM catches what comes in through the windows (manual changes,
experiments, emergency changes). Together they cover both paths. Besides, the right way to close the
console "hole" isn't to give up on policy as code but to <em>restrict the console</em>: limit who can change
infrastructure by hand (the rest goes through the pipeline), and use organisation-level guardrails, which
really do apply to <em>any</em> change, from code or from the console, for the truly non-negotiable rules.
The goal is to push more and more changes onto the controlled path and watch with CSPM the ones that slip
through. Giving up on prevention because "it doesn't cover 100%" is the all-or-nothing fallacy: preventing
80% of flaws at the source and catching the other 20% with detection is incomparably better than chasing
all of them afterwards. Defence in depth isn't a single perfect wall: it's several imperfect layers that
together don't let things through.</p>
</details>
{{< /rawhtml >}}

## Conclusion

With infrastructure as code, IaC scanners and policy as code shift security left: they block
misconfigurations in the pull request, preventing them instead of chasing them, with clear guardrails
instead of blind gates. So far we've dealt with "classic" resources; the next chapters tackle platforms
with needs of their own, starting with the most widespread one: [managed Kubernetes
security]({{< relref "post/kubernetes-gestito-sicurezza" >}}).
