---
title: "Least privilege and Just-in-Time access"
description: "Standing permissions are security debt: they pile up, nobody removes them, and a compromised account inherits all of them. Zero Trust grants the least privilege for the shortest time: Just-in-Time, Just-enough-access."
slug: "least-privilege-e-jit"
date: 2026-07-21T09:00:00+02:00
lastmod: 2026-07-21T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Identity
    - Hardening
keywords:
    - least privilege
    - Just-in-Time
    - JIT access
    - privilege creep
    - PAM
image: "cover-en.jpg"
toc: true
links:
  - title: "NIST SP 800-207 — Zero Trust Architecture"
    description: "The principle of least privilege in Zero Trust architecture."
    website: https://csrc.nist.gov/pubs/sp/800/207/final
---

## Why it matters

The third of the [five principles]({{< relref "post/zero-trust-i-cinque-principi" >}}) is least
privilege, and it is often the most betrayed. In real organisations permissions **pile up**:
someone gets access for a project, the project ends, the permission stays. Years later,
accounts with dozens of forgotten privileges are the norm. And when one of those accounts is
compromised, the attacker inherits every permission in one go. Zero Trust answers by giving the
**least** access for the **shortest time**.

## Privilege creep

```mermaid
flowchart LR
    A[New role] --> P1[+ access project X]
    P1 --> P2[+ temporary access Y]
    P2 --> P3[+ 'needed for a moment' Z]
    P3 --> ACC["Account with 30 permissions,<br/>3 actually used"]
    style ACC fill:#fde2e4,stroke:#e63946
```

"Privilege creep" is entropy: adding a permission is easy and asked for, removing it is something nobody
ever asks for. The result is an attack surface that grows silently. The solution is not
remembering to revoke (it doesn't happen), it is making permissions **temporary by construction**.

## Two axes: enough and in-time

- **Just-enough-access (JEA)**: not "admin access", but exactly the permission for the task:
  reading that table, restarting that service, nothing more.
- **Just-in-Time (JIT)**: the permission is not permanent, it is **requested at the moment** of need, is
  granted for a short window, and **expires** on its own.

Together: instead of "Alice is database administrator", you have "Alice can *request* 1 hour of
write access to the database, with a reason, and the access disappears on its own".

## The Just-in-Time flow

```mermaid
sequenceDiagram
    participant U as User
    participant B as JIT broker (PDP)
    participant R as Resource
    U->>B: requests access (task, duration)
    B->>B: evaluates policy + optional approval
    B->>R: grants temporary permission (e.g. 60 min)
    Note over R: access active, logged
    Note over B,R: at expiry the permission is revoked automatically
```

The point is not only the expiry: it is that every elevation is **explicit, justified and logged**. The
"resting" state of every identity is the minimum; elevation is the tracked exception, not the rule.

## The most dangerous accounts: admins

Where JIT matters most is on privileged accounts. An administrator who stays admin 24/7 is a
permanent target. With **PAM (Privileged Access Management)** in JIT mode, nobody is admin
by default: you become one for an approved, tracked session, with ephemeral credentials. A
compromised admin account with no *active* privileges at that moment is worth far less.

```text {hl_lines=[2,3]}
# conceptual model
normal state:    permissions = { minimum for the role }
JIT elevation:   request + (approval) → temporary permission with TTL
expiry:          permission revoked automatically, back to the minimum
```

## The link with the rest

Least privilege does not live on its own: it only makes sense if [identity]({{< relref "post/identita-il-nuovo-perimetro" >}})
is strong (otherwise you don't know whom you are granting to), if the [PDP]({{< relref "post/pdp-pep-il-motore-delle-policy" >}})
evaluates the requests, and if everything is [logged]({{< relref "post/telemetria-e-analytics-zero-trust" >}})
(otherwise the elevation cannot be verified). The same principle applies to workloads: a service
gets minimal scopes and short-lived tokens, not an all-powerful key.

## Lab

With an access broker or a script that manages temporary permissions (e.g. on a DB or via sudo with
a timeout):

1. Start from a user with no privileges on a resource.
2. Implement a JIT request that grants a permission with a TTL (e.g. write access for 15
   minutes).
3. Verify access during the window and automatic revocation at expiry.
4. Record every request and elevation in a log and read it back: who, what, when, why.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> doesn't asking for access every time and waiting for it to expire slow down administrators' work until it becomes unbearable?</summary>
<p>That is the real tension between security and operations, and you manage it by dosing friction to risk. The mistake
is thinking every elevation requires a slow human approval: most can be
<em>auto-approved</em> by policy (valid identity, compliant device, working hours), granted
in a few seconds with automatic expiry. The administrator barely notices, but the
resting state stays at the minimum. Manual approval is reserved for truly sensitive actions
(production, critical data), where a few minutes of waiting is an acceptable price for a rare
operation. And the benefit is concrete for admins themselves: not being a target with permanent privileges
means that a stolen credential of theirs, on its own, opens nothing. JIT done badly is bureaucracy;
done well, it is invisible when risk is low and present only where needed: the same logic
as adaptive access.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Standing permissions are debt that piles up and that a compromised account inherits in full.
Zero Trust makes them temporary by construction: least privilege (just-enough) granted at
the moment of need (just-in-time) and revoked on its own, with every elevation justified and logged, especially
for administrators. So far we have talked about users; the next chapters apply the same
logic to services, starting from workload identity with mTLS.
