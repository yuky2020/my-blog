---
title: "IAM: identity and access"
description: "In the cloud the perimeter is no longer the network: it's identity. IAM governs who (user, group, role or service) can do what on which resources, through policies evaluated on every API request. Understanding principals, policies, roles and the evaluation model is the foundation all cloud security rests on."
slug: "iam-identita-e-accessi"
date: 2026-06-30T09:00:00+02:00
lastmod: 2026-06-30T09:00:00+02:00
categories:
    - Cloud
tags:
    - Cloud
    - IAM
    - Identity
keywords:
    - IAM
    - identity access management
    - policy IAM
    - ruoli cloud
image: "cover-en.jpg"
toc: true
links:
  - title: "AWS IAM — User Guide"
    description: "Complete reference on IAM users, roles and policies."
    website: https://docs.aws.amazon.com/IAM/latest/UserGuide/
  - title: "Google Cloud IAM — Overview"
    description: "GCP's IAM model: members, roles and bindings."
    website: https://cloud.google.com/iam/docs/overview
---

## Why it matters

In the traditional network, if you were "inside" the perimeter you were largely trusted. In the cloud that
perimeter doesn't exist: every resource is an API endpoint reachable from the Internet, and the only thing
standing between an attacker and your data is **who can call that API**. That's why people say that in the
cloud **identity is the new perimeter**. IAM (Identity and Access Management) is the system that decides,
on every single request, whether to allow or deny it.

## The four basic concepts

```mermaid
flowchart LR
    PR["PRINCIPAL<br/>who makes the request<br/>(user, role, service)"] -->|asks| AC["ACTION<br/>what it wants to do<br/>(e.g. read object)"]
    AC -->|on| RS["RESOURCE<br/>on what<br/>(e.g. this bucket)"]
    POL["POLICY<br/>the rules"] -.evaluates.-> DEC{Allow<br/>or deny?}
    PR --> DEC
    AC --> DEC
    RS --> DEC
    style POL fill:#fde2e4,stroke:#e63946
```

Every request is the triple **principal → action → resource**, and **policies** are the rules that
evaluate it. A policy is essentially a list of "this principal can (or cannot) perform these actions on
these resources, under these conditions".

## Users, groups, roles

- **User**: a long-term identity for a person (or, historically, for an app, which you should avoid).
- **Group**: a set of users that get permissions in bulk, so you don't repeat them one by one.
- **Role**: an identity that can be *assumed* temporarily, with no permanent credentials. It's the key tool
  of the cloud: a VM, a function or a user "assumes" a role and gets expiring credentials. Roles avoid
  static keys, the number one weak point.

## The evaluation model: deny by default

The golden rule of almost every cloud IAM:

```text {hl_lines=[2,4]}
1. Start from: EVERYTHING DENIED (implicit deny)
2. An explicit Allow grants the permission
3. ...but an explicit Deny ALWAYS WINS over any Allow
4. Result: access only if there is an Allow and NO applicable Deny
```

*Implicit deny* means that if no policy grants an action, it's denied. And an **explicit deny beats any
allow**: useful for putting up guardrails that no later permission can get around. On AWS there are also
permission boundaries and organisation-level SCPs; on GCP, inheritance along the hierarchy; on Azure,
RBAC roles with scope. The names change, the "deny unless explicitly allowed" logic doesn't.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> IAM with policies, roles and conditions looks enormously more complicated than "user and password with some permissions". Isn't all this complexity over-engineering?</summary>
<p>It only looks excessive until you see what it has to govern: not "a user accessing an app", but
<em>any principal (person, server, function, pipeline, a service from another account) calling any of the
provider's thousands of APIs on any of your resources, from anywhere in the world</em>. "User and password
with some permissions" is enough for a single application; it isn't enough for a system where the caller is
often a machine, there are hundreds of resources, and granting one permission too many to the wrong
identity exposes data to the Internet. IAM's complexity isn't gratuitous: every piece solves a real
problem. <em>Roles</em> exist to get rid of static keys, the main cause of stolen credentials.
<em>Conditions</em> (from which IP, with what MFA, towards which network) exist to narrow a permission to
its legitimate context. <em>Explicit deny</em> and organisation guardrails exist to set hard limits that
not even a careless administrator can widen. <em>Least privilege</em>, which we'll see in the next
chapter, needs this granularity to be expressible at all. The real choice isn't "simple or complex IAM",
but "fine-grained control of who-can-do-what, or coarse permissions that for convenience always end up too
broad". In the cloud, where an over-broad permission means exposed data, granularity is the price of
security, and with good practices (groups, roles, reusable policies) you can manage it without going
mad.</p>
</details>
{{< /rawhtml >}}

## Conclusion

IAM is the perimeter of the cloud: it evaluates every request as principal-action-resource against the
policies, starting from everything denied, with explicit deny always winning. Users, groups and above all
assumable roles are its building blocks. Having this model clear is the prerequisite for the rule that
makes IAM actually secure, granting as little as possible: the [principle of least
privilege]({{< relref "post/principio-minimo-privilegio" >}}), the next chapter.
