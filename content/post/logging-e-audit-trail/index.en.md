---
title: "Logging and audit trails"
description: "You can't protect what you can't see, or investigate an incident without traces. In the cloud every API action leaves a record in the audit trail: who did what, when, from where. Turning it on everywhere, protecting it from tampering and centralising it is the basis of all detection and every investigation. CloudTrail, Activity Log, Audit Logs."
slug: "logging-e-audit-trail"
date: 2026-09-01T09:00:00+02:00
lastmod: 2026-09-01T09:00:00+02:00
categories:
    - Cloud
tags:
    - Cloud
    - Logging
    - Audit
keywords:
    - audit trail
    - CloudTrail
    - activity log
    - log centralizzati
image: "cover-en.jpg"
toc: true
links:
  - title: "AWS CloudTrail — User Guide"
    description: "The service that records every API call in the account."
    website: https://docs.aws.amazon.com/awscloudtrail/latest/userguide/
  - title: "Google Cloud — Audit Logs"
    description: "Who did what, where and when across GCP resources."
    website: https://cloud.google.com/logging/docs/audit
---

## Why it matters

Visibility is the precondition for everything else: you can't detect an attack you don't see, you can't
investigate an incident without traces, you can't prove compliance without records. The cloud has a
huge advantage here: **every action goes through an API**, and every API call can be recorded. The
**audit trail** (CloudTrail on AWS, Activity Log on Azure, Audit Logs on GCP) answers the basic
question of every investigation: *who did what, when, from where, successfully or not*.

## What the audit trail records

```mermaid
flowchart LR
    U["Someone<br/>(user, role, service)"] -->|"API call"| API[Cloud control plane]
    API -->|action performed| R[Resource]
    API -->|"records: who, what,<br/>when, from where, outcome"| LOG[(Audit trail)]
    style LOG fill:#fde2e4,stroke:#e63946
```

Every audit trail entry says: the **identity** that acted, the **action** (which API), the **resource**
touched, the **time**, the **source IP** and the **outcome**. From this you rebuild a timeline: who
created that admin role, who made that bucket public, which IP started that suspicious sequence.
Without it, an incident is a black hole.

## The three rules of the audit trail

```text {hl_lines=[1,2,3]}
1. ON EVERYWHERE   → every account, every region (attacks pick the dark corners)
2. TAMPER-PROOF    → logs in a separate account, write-once, out of the admins' reach
3. CENTRALISED     → aggregated in one place, to correlate and search
```

Point 2 is crucial and often neglected: an attacker who gains privileges immediately tries to **erase
their tracks**. If the logs live in the same account they compromised, they can delete them. So send
them to a **separate write-only account** (log archive account), with immutability on (object lock), so
that nobody, not even an admin of the production account, can alter them.

## Control plane and data plane

Two levels of logs, with different costs and volumes:

- **Control plane**: *management* actions (create a VM, change a policy, delete a bucket). Manageable
  volume, very high security value. **Always on.**
- **Data plane**: actions *on the data* (read this object, invoke this function). Huge and expensive
  volume, but essential for sensitive data. Turn it on **selectively** where you need to know who
  accesses what.

## Conclusion

The audit trail records who-did-what on every API: turn it on everywhere, make it tamper-proof in a
separate account, and centralise it. It is the raw material of cloud security. But raw logs on their own
warn you about nothing: someone or something has to read them and recognise the threats. That is the
step from recording to [threat detection in the cloud]({{< relref "post/threat-detection-cloud" >}}), the
next chapter.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> recording every API call produces huge volumes of logs that nobody will ever read and that cost money to store. Isn't it just hoarding useless data "to be safe"?</summary>
<p>It would be useless hoarding if logs were meant to be <em>read by hand</em>, but that isn't their
purpose: they exist to be <em>queried when needed</em> and <em>analysed automatically all the time</em>, and
in both cases the value is real and out of proportion to the cost. Think about the moment of the incident:
today you find out that a role was compromised three weeks ago. Without an audit trail you have no way of
knowing what the attacker did in those three weeks: which data they read, which resources they created,
whether they left backdoors. With the audit trail you rebuild the whole timeline and know exactly how big
the damage is and what to clean up. That single use pays for years of storage. But logs don't sit
passively waiting for the incident: their daily value is feeding <em>automatic detection</em> (the next
chapter), systems that read the stream in real time and flag the anomaly, the login from a new country,
the mass deletion, the privilege escalation. No human reads raw logs; machines do, constantly. On cost:
control plane logs, the most precious ones, are modest in volume and cheap; data plane logs, the bulky
ones, are turned on selectively only where the data justifies it, and archived on low-cost cold storage
with retention policies. The real "useless hoarding" would be keeping logs without ever querying or
analysing them, but the fix is to analyse them, not to stop collecting them. Turning logs off to save
money is like removing the security cameras because "nobody watches the tapes": the point is having them
when you need to look back.</p>
</details>
{{< /rawhtml >}}
