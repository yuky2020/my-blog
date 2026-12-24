---
title: "Multi-account and landing zones"
description: "Putting everything in a single cloud account is convenient until it becomes unmanageable and dangerous. Splitting by account (production, development, logs, security) creates strong isolation boundaries and limits the blast radius. The landing zone is the blueprint that structures a cloud organisation with central guardrails, purpose-built accounts and policies nobody can override."
slug: "multi-account-landing-zone"
date: 2026-10-13T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Cloud
tags:
    - Cloud
    - Multi-account
    - Landing Zone
keywords:
    - multi-account
    - landing zone
    - organizzazione cloud
    - SCP guardrail
image: "cover-en.jpg"
toc: true
links:
  - title: "AWS — Organizing your environment with multiple accounts"
    description: "Guidance on structuring multiple accounts and guardrails."
    website: https://docs.aws.amazon.com/whitepapers/latest/organizing-your-aws-environment/organizing-your-aws-environment.html
  - title: "Google Cloud — Landing zone design"
    description: "Designing the resource hierarchy and organisation policies."
    website: https://cloud.google.com/architecture/landing-zones
---

## Why it matters

At first a single cloud account is convenient: everything in one place. Then teams, projects and
environments grow, and that account becomes one big space where production and experiments live together,
where a mistake or a compromise in one corner can touch everything, and where permissions
turn into an unmanageable tangle. Splitting by **account** (or project/subscription) creates the strongest
boundaries the cloud offers: an identity or a misconfiguration in one account **does not** cross the
boundary into another, unless somebody deliberately opens access between the two.

## The account as the unit of isolation

```mermaid
flowchart TD
    ORG[Organisation<br/>+ central guardrails] --> SEC[Security/Log account<br/>immutable audit trails]
    ORG --> PROD[Production account]
    ORG --> DEV[Development account]
    ORG --> SANDBOX[Sandbox account<br/>free experimentation]
    style SEC fill:#fde2e4,stroke:#e63946
```

The account boundary is the sharpest form of a [contained blast
radius]({{< relref "post/principio-minimo-privilegio" >}}): production separated from development (a
mistake in dev doesn't touch customers), a dedicated **log and security** account that collects the
[immutable audit trails]({{< relref "post/logging-e-audit-trail" >}}) out of reach of whoever
administers production, and a sandbox where you can experiment without putting the rest at risk.

## Organisation guardrails

Separating accounts isn't enough: you need rules that apply *to all of them*, which no administrator of a
single account can get around. These are the **guardrails** at organisation level:

```text {hl_lines=[2,3]}
Examples of non-overridable guardrails (SCP / organization policy):
  - forbid disabling the audit trail in any account
  - allow only certain regions (less surface and drift)
  - prevent storage from being made public, organisation-wide
  - forbid creating users with static keys (roles/federation only)
```

On AWS these are **SCPs (Service Control Policies)**, on GCP **organization policies**, on Azure
**Azure Policy** with management groups. They are an [explicit
deny]({{< relref "post/iam-identita-e-accessi" >}}) at a higher level: they define the *maximum*
set of permissions possible in an account, a ceiling that not even a local admin can break through.

On AWS there is an important exception: SCPs **do not apply to the organisation's management account**. That's why nothing
should run there, and access to it should be cut to the minimum.

## The landing zone

Building all this by hand, over and over, is slow and inconsistent. The **landing zone** is the blueprint
(often automated with tools such as Control Tower, or with IaC) that creates new accounts **already
compliant**: with guardrails applied, the audit trail enabled and centralised, baseline networking and federated
access configured. Every new team or project starts from a secure base instead of an empty
account to be secured after the fact: [prevention instead of
chasing]({{< relref "post/iac-sicuro-policy-as-code" >}}) applied to the structure itself.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> don't dozens of separate accounts multiply the management work (permissions, network, access replicated everywhere) and make everything more complicated than one well-organised account with tags?</summary>
<p>It looks that way, but it's the opposite: past a certain scale, many accounts <em>reduce</em> the real
complexity, while the single account "well organised with tags" becomes unmanageable precisely because tags are
not a boundary, they are a label. The key difference is that an account is a <em>strong boundary</em> and a
tag is a <em>weak convention</em>. In a single account, the separation between production and development
exists only as long as every single IAM policy respects it scrupulously: a badly written wildcard, a
role that is too broad, a resource missing the right tag, and the boundary evaporates. And you have to trust that thousands of
permissions are all correct, forever. With separate accounts, production and development don't touch
by default: crossing the boundary takes permissions granted by <em>both</em> sides, so
a badly written wildcard on one side alone isn't enough. The isolation is structural, not conventional. This simplifies security reasoning enormously: "what can
this compromise touch?" has a much shorter answer (this account and the few explicit links), not "it depends on how
all the tags and all the policies are written". As for the replicated work: that is exactly what the landing zone automates. You don't
configure each account by hand, you generate it already compliant from a blueprint, and the central guardrails apply to
all of them in one go. You manage the rules <em>once</em> at organisation level, not account by
account. Paradoxically, the single account needs <em>more</em> constant vigilance (every permission is a
potential hole in the boundary), while many accounts need good automation up front and then hold up
on their own. The complexity doesn't vanish: it moves from endless, fragile surveillance to a solid, lasting
initial structure.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Splitting by account creates strong isolation boundaries (production, development, logs/security, sandbox),
organisation guardrails impose rules on all of them that nobody can override, and the landing zone generates
accounts that are compliant from the start. It's the scaffolding that holds the whole series together. The formal
requirements of law and contracts are built on top of this structure: [compliance and governance in the
cloud]({{< relref "post/compliance-e-governance-cloud" >}}), the next chapter.
