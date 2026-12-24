---
title: "CSPM: security posture"
description: "Most cloud breaches start with misconfigurations, not exploits. CSPM (Cloud Security Posture Management) continuously scans your environment against benchmarks and best practices, flagging what is misconfigured before someone takes advantage of it. How it works, what it finds, and why the real challenge is moving from finding to fixing."
slug: "cspm-postura-sicurezza"
date: 2026-09-15T09:00:00+02:00
lastmod: 2026-09-15T09:00:00+02:00
categories:
    - Cloud
tags:
    - Cloud
    - CSPM
    - Posture
keywords:
    - CSPM
    - posture management
    - misconfiguration
    - CIS benchmark cloud
image: "cover-en.jpg"
toc: true
links:
  - title: "CIS Benchmarks"
    description: "Secure configuration benchmarks for the major cloud providers."
    website: https://www.cisecurity.org/cis-benchmarks
  - title: "AWS Security Hub"
    description: "Centralized security posture and automated checks."
    website: https://docs.aws.amazon.com/securityhub/latest/userguide/
---

## Why it matters

[Threat detection]({{< relref "post/threat-detection-cloud" >}}) tells you when someone is
attacking you. CSPM answers a question that comes *earlier*: does my configuration leave me exposed?
Since the vast majority of cloud incidents stem from **misconfigurations** (a public bucket, an open
security group, logging turned off, encryption not enabled), the most effective way to reduce risk is
to find and close those gaps *before* anyone exploits them. **Cloud Security Posture Management** does
exactly that, continuously.

## The CSPM cycle

```mermaid
flowchart LR
    SCAN[Scan all<br/>resources] --> CMP[Compare against<br/>benchmarks and policies]
    CMP --> FIND[List the<br/>misconfigurations]
    FIND --> FIX[Fix manually<br/>or automatically]
    FIX --> SCAN
    style CMP fill:#fde2e4,stroke:#e63946
```

CSPM continuously reads the state of every resource in your environment and compares it against a set
of rules: **CIS benchmarks**, provider best practices, and your own custom policies. It produces a
prioritized list of deviations and ideally closes the loop with **remediation**, either manual or
automated.

## What it typically finds

```text {hl_lines=[2,3,4]}
Recurring CSPM findings:
  - public or unencrypted storage
  - security groups with 0.0.0.0/0 on sensitive ports (22, 3389, 3306...)
  - audit trail disabled or not centralized
  - users without MFA, old access keys never rotated
  - roles with unnecessary administrative permissions
```

These are the same topics from previous chapters (identity, storage, networking, logging), now viewed
through the lens of *continuous checking*: configuring things properly once is not enough, because
cloud environments change every day and posture **drifts** over time. Someone opens a port "for a
test", spins up a bucket on the fly, or grants one permission too many. CSPM catches that drift.

## The bottleneck: from finding to fixing

Turning on CSPM for the first time in a mature environment often returns **thousands** of findings.
The risk is paralysis. The key is to **prioritize by real risk**, not by count: a public bucket with
customer data matters more than a hundred cosmetic warnings. And wherever possible, **prevent instead
of fixing**: many misconfigurations should never be created in the first place if infrastructure is
defined as code and checked *before* deployment. That bridges directly into the next chapter.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if CSPM finds thousands of issues and nobody can close them all, isn't it just a tool that produces anxiety and an endless list that makes everything look broken?</summary>
<p>It is a real risk. Used poorly, a CSPM generates an overwhelming list that demoralizes instead of
helping. Still, the endless list is not a flaw in the tool: it is an honest snapshot of security debt
that <em>already existed</em>, just out of sight. Those thousand issues were there before CSPM; you
simply could not see them, which is worse, not better. The value comes from not treating the list as
an "all or nothing" task. First, <em>prioritize by risk</em>: not all findings are equal, and a good
CSPM weights them by Internet exposure, data sensitivity, and privileges involved. Closing ten
critical findings is worth more than closing a thousand cosmetic ones, and you tackle those ten right
away. Second, <em>stop the bleeding</em>: put preventive guardrails in place so <em>new</em> issues
cannot be created anymore (account-level public access blocks, organization policies), stopping the
list from growing while you burn down the backlog. Third, <em>measure the trend, not the total</em>:
the goal is not "zero findings" today, which is unrealistic, but a downward curve and a shorter time
to fix critical issues. Fourth, <em>automate the obvious fixes</em>: many findings (enabling
encryption, missing tags, turning on logging) can be remediated automatically without human
intervention. An endless list is only scary if you stare at it like a wall. Treated as a prioritized
queue where you pull off the things on fire first, it is exactly what you needed to know where to
step in. The alternative, not knowing, is not less anxiety: it is just ignorance that feels calm
until the breach hits.</p>
</details>
{{< /rawhtml >}}

## Conclusion

CSPM continuously scans your environment against benchmarks and policies, flagging misconfigurations
(the primary cause of breaches) before they get exploited. The real challenge is prioritizing by risk
and, better yet, preventing them. Preventing means checking configuration *before* deployment, while
it is still code. That is the topic of the next chapter, [secure Infrastructure as Code and policy as
code]({{< relref "post/iac-sicuro-policy-as-code" >}}).
