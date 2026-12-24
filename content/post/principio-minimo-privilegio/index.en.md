---
title: "The principle of least privilege"
description: "Granting only the permissions strictly needed, and nothing more, is the rule that contains the damage when something goes wrong. In the cloud it means avoiding wildcards, starting from zero and widening, using temporary permissions and reviewing what is no longer needed. How to go from broad, convenient policies to tight, safe ones."
slug: "principio-minimo-privilegio"
date: 2026-07-07T09:00:00+02:00
lastmod: 2026-07-07T09:00:00+02:00
categories:
    - Cloud
tags:
    - Cloud
    - Least Privilege
    - IAM
keywords:
    - privilegio minimo
    - least privilege
    - policy IAM
    - wildcard IAM
image: "cover-en.jpg"
toc: true
links:
  - title: "AWS — Security best practices in IAM"
    description: "Official recommendations on least privilege and policies."
    website: https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html
  - title: "CIS Benchmarks"
    description: "Secure configuration benchmarks, including IAM controls."
    website: https://www.cisecurity.org/cis-benchmarks
---

## Why it matters

[IAM]({{< relref "post/iam-identita-e-accessi" >}}) gives you the power to grant permissions with
surgical precision. **Least privilege** is the discipline of using it well: give every identity
*only* the permissions it needs for its task, and nothing more. It is not a purist's quirk: it is what
turns a stolen credential from a catastrophe into a contained incident. If a compromised application
can read a single bucket, the damage ends there; if it could do `*` on everything, you have lost
the whole account.

## The blast radius

```mermaid
flowchart TD
    C[Compromised credential] --> Q{What permissions<br/>did it have?}
    Q -->|"Admin / wildcard *"| B[Huge radius:<br/>the whole account at risk]
    Q -->|"Only the strict minimum"| S[Minimal radius:<br/>damage contained to one resource]
    style B fill:#fde2e4,stroke:#e63946
    style S fill:#d8f3dc,stroke:#2d6a4f
```

The question that matters after every compromise is "what could this identity do?". Least
privilege is what makes the answer acceptable. It is called the **blast radius**: every
extra permission widens it.

## The three antipatterns to avoid

```text {hl_lines=[1,2,3]}
"Action": "*"             → can do ANYTHING on that service
"Resource": "*"           → on ANY resource, not just its own
admin role "for convenience" → assigned to an app that uses 2% of it
```

Wildcards are convenient while you develop and lethal in production. The right pattern is the opposite:
**start from zero permissions and add only what fails**: run the application, look at which
API calls are denied, grant *exactly* those. The providers' access analysis tools
(access analyzer, policy advisor) help you find permissions granted but never
used, to be removed.

## Temporary beats permanent

Least privilege also has a *time* dimension. Elevated permissions that are rarely needed (a
deploy, an emergency operation) should not be left always on: better to grant them **just-in-time**,
with expiry, through a role that can be assumed only when needed and is tracked. A permission that only exists
for the ten minutes it is needed cannot be abused the rest of the time.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> starting from zero and adding every permission that fails is painfully slow and frustrating. In a team that has to ship, isn't it more pragmatic to give broad permissions and tighten "later"?</summary>
<p>It is the most common and most expensive trap in the cloud, because that "later" almost never comes,
and attackers know it well too. Granting broad permissions "for now" creates three problems that reinforce each other.
First, <em>later never comes</em>: once the app works with broad permissions, nobody goes back to
tighten them, because restricting risks breaking something in production and gives no visible
benefit. It is invisible work that only gets done after an incident. Second, <em>broad permissions
become invisible</em>: with dozens of roles and wildcards scattered around, nobody knows who can do what any more, and
when the audit or incident arrives, you discover that half the organisation has had "temporary" admin access for
two years. Third, <em>the habit spreads</em>: the broad role copied once gets reused, and broadness
becomes the de facto standard. The truly pragmatic point is that starting tight costs <em>less</em>
over time, not more: today tools generate the minimal policy from usage logs almost
automatically. You start from a permissive development policy <em>in a test environment</em>, record what
it really uses, and promote the ready-made tight version to production. So development speed stays,
but what goes to production is already minimal. The shortcut "broad now, tight later" is not pragmatism: it is
security debt paid all at once, with interest, on the day of the breach.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Least privilege contains the blast radius of every compromised credential: no wildcards,
start from zero and widen only as needed, prefer temporary over permanent. But there is
a whole class of identities that often gets permissions that are too broad and credentials that last too long:
applications and servers. How to give them those safely is the subject of [workload
identity]({{< relref "post/identita-dei-workload" >}}), next chapter.
