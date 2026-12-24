---
title: "Incident response in the cloud"
description: "However much you prevent, sooner or later an incident happens: a leaked key, an abused role, exfiltrated data. Responding in the cloud has its own rules: contain through IAM and the network, collect ephemeral evidence before it vanishes, use the APIs to automate. The phases of the response, what changes compared to on-premise, and why preparing in advance is everything. The end of the series."
slug: "incident-response-cloud"
date: 2026-10-27T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Cloud
tags:
    - Cloud
    - Incident Response
    - Forensics
keywords:
    - incident response cloud
    - cloud forensics
    - contenimento
    - DFIR cloud
image: "cover-en.jpg"
toc: true
links:
  - title: "NIST SP 800-61 — Incident Handling Guide"
    description: "The reference guide to handling security incidents."
    website: https://csrc.nist.gov/pubs/sp/800/61/r3/final
  - title: "AWS — Security Incident Response Guide"
    description: "How to prepare for and respond to incidents in AWS environments."
    website: https://docs.aws.amazon.com/security-ir/latest/userguide/
---

## Why it matters

The whole series has been about prevention: reducing the likelihood and the blast radius. But security
is never absolute. A key will leak, a role will be abused, a dependency will hide a flaw.
**Incident response** is what decides whether that event becomes a contained hiccup or a disaster.
And in the cloud it has its own rules: new tools in your favour (every action is an API, every resource can
be cloned) and new traps to know about (evidence is ephemeral, the infrastructure shifts under your feet).

## The phases, cloud edition

```mermaid
flowchart LR
    P[Preparation] --> D[Detection]
    D --> C[Containment]
    C --> E[Eradication]
    E --> R[Recovery]
    R --> L[Lessons learned]
    L -.improves.-> P
    style C fill:#fde2e4,stroke:#e63946
```

- **Preparation**: before the incident. Roles and responsibilities defined, break-glass access ready,
  runbooks written, [centralised, immutable logs]({{< relref "post/logging-e-audit-trail" >}}) already
  on. Almost all of your success is decided here.
- **Detection**: the alarm from [threat detection]({{< relref "post/threat-detection-cloud" >}}) or
  from a report. You qualify it: is it real? what does it touch?
- **Containment**: stop the bleeding without destroying the evidence (below).
- **Eradication and recovery**: remove the attacker's access, rebuild from a clean state.
- **Lessons learned**: what made the incident possible and how to avoid it, which feeds back into preparation.

## Cloud containment: fast and surgical

In the cloud, containment uses IAM and APIs, and it is much faster than on-premise:

```text {hl_lines=[2,3,4]}
Containing a compromised credential / resource:
  - disable the key AND revoke active sessions (already issued tokens stay valid)
  - isolate the resource with a "quarantine" security group (deny all traffic)
  - do NOT shut down the VM right away: you would lose volatile memory (evidence)
  - revoke the KMS key if the encrypted data is at risk
```

Containment through identity is the most powerful move: disabling an identity cuts access
everywhere, in moments. It is the upside of the fact that in the cloud [identity is the
perimeter]({{< relref "post/iam-identita-e-accessi" >}}).

Two traps. **Temporary credentials already issued** survive a change to the role: you have to deny them
explicitly, on AWS with "Revoke active sessions", which blocks tokens issued before that moment. And changing the
security group **may not close connections that are already open**: to cut them immediately you also need a rule at
the subnet level (NACL).

## Evidence is ephemeral: capture first

This is the cloud trap. A compromised VM, if you stop or terminate it, **vanishes** along with its
memory and often its disk. Cloud forensics uses the APIs to *capture before acting*:

- **Snapshot** of the compromised resource's disk, copied into an isolated forensic account.
- **Dump** of volatile memory while the machine is still alive.
- **Isolate, don't destroy**: put the resource in network quarantine to stop it, but keep it alive
  so you can analyse it.

Much of this can be **automated**: a playbook that, when an alarm fires, isolates the resource,
takes a snapshot and a memory capture, revokes the credentials involved and opens a ticket, in seconds, without
waiting for a human. It is the cloud advantage applied to response.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I have done all the prevention from the previous chapters well (tight identities, segmented network, detection, looked-after posture), doesn't incident response become a plan I will never use? Isn't it time invested in a scenario I have made unlikely?</summary>
<p>It is time invested in a scenario you have made <em>unlikely but not impossible</em>, and that is
exactly the condition where preparing matters more, not less. Prevention reduces the frequency and severity
of incidents, it does not zero them: there is always the vulnerability nobody knows about yet, the dependency
compromised upstream, human error, a supplier's credential, the attack no control anticipates.
Precisely because you have made the incident rare, when it arrives your team <em>will have no practice</em>:
nobody will remember off the top of their head how to take a forensic snapshot, who has the authority to revoke a
production role, where the logs are, whom to call. The value of preparation is not "knowing that one day it
will be useful", it is <em>turning panic into procedure</em>: in the middle of a real incident, under pressure,
with data possibly leaving in real time, the difference between an hour and a day of containment is a
runbook already written and tested. And there is a subtler point: preparing the response <em>improves
prevention</em>. Writing runbooks forces you to ask "if X were compromised, how would I contain it, would I
have the logs, could I isolate it?", and those questions uncover holes in prevention that you would otherwise
not see (a missing log, a non-existent break-glass access, a resource you cannot isolate). Exercises
(tabletop, simulations) are worth it even when the incident never comes, because they train the
team and validate the architecture. Finally, incident response is not only technical: it is deciding <em>in advance</em>
who communicates, to whom, with which legal obligations, things you cannot improvise while the incident is
under way. Prevention buys you time and peace of mind; preparing the response is the insurance you
pay little for and that, on the only day you need it, is worth everything it cost.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Cloud incident response contains through IAM and the network (fast, surgical), captures ephemeral evidence
*before* acting, and automates playbooks through the APIs, but almost everything is decided in the
preparation done beforehand. This closes **Cloud security in practice**: from the shared responsibility
model to incident response, with one common thread. In the cloud identity is the
perimeter and configuration is the battlefield, and security is not a product you buy
but a discipline you practise at every layer. To go through the path again from the start, head back to the
[series roadmap]({{< relref "post/sicurezza-cloud-la-serie" >}}).
