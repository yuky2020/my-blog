---
title: "Logging and detection for DevSecOps"
description: "You can't respond to what you can't see. Cluster audit logs, pipeline logs, runtime events: which signals to collect, how to make them tamper-proof and how to turn them into actionable detections instead of a data lake nobody looks at."
slug: "logging-detection-pipeline"
date: 2026-09-01T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - Logging
    - Detection
keywords:
    - audit log
    - detection
    - SIEM
    - observability
    - Kubernetes audit
image: "cover-en.jpg"
toc: true
links:
  - title: "Kubernetes — Auditing"
    description: "How to configure API server audit logging."
    website: https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/
  - title: "MITRE ATT&CK"
    description: "The knowledge base of adversary tactics and techniques."
    website: https://attack.mitre.org/
---

## Why it matters

[Vulnerability management]({{< relref "post/vulnerability-management-triage" >}}) sorts what we
know; [runtime security]({{< relref "post/runtime-security-falco" >}}) detects anomalous
behaviour. But both depend on *seeing*. Without logs, a successful attack is invisible: you don't know it
happened, you don't know what was touched, you can't respond. Logging is the system's memory, and
detection is what makes it useful. It extends the topic of [SIEM and log
correlation]({{< relref "post/siem-log-correlation" >}}) to the DevSecOps world: pipeline, cluster, runtime.

## Which signals, where

```mermaid
flowchart TD
    PIPE[CI/CD pipeline:<br/>who deployed what,<br/>access to secrets] --> AGG[Central<br/>aggregation]
    K8S[K8s audit log:<br/>API calls,<br/>exec in pods, RBAC] --> AGG
    RUN[Runtime / Falco:<br/>processes, network, files] --> AGG
    APP[App:<br/>auth, errors,<br/>data access] --> AGG
    AGG --> DET[Detection<br/>+ correlation]
    DET --> ALERT[Actionable alerts]
    style DET fill:#fde2e4,stroke:#e63946
```

The four streams that matter in DevSecOps:

- **Kubernetes audit log**: every API call — who created what, who read which
  secrets, who did `exec` in a pod. It is the primary source for investigating a cluster
  compromise. Check that it is **on**: in many clusters, even managed ones, it isn't by default.
- **Pipeline logs**: who triggered which deploy, who accessed which secrets, which
  gate exceptions were used. The pipeline is a target: it has to be watched.
- **Runtime events** (Falco/eBPF): anomalous container behaviour.
- **Application logs**: authentications, errors, access to sensitive data.

## Tamper-proof

An experienced attacker, once inside, wipes their tracks. If logs live where the
workload runs, they can alter them. So security logs have to be **shipped out** to an append-only,
access-restricted store that the compromised workload can neither write to nor delete from. It is the
non-repudiation principle from STRIDE: logs are needed precisely when someone says "it wasn't me" and you have to be able to check.

```text {hl_lines=[2]}
Logs on the compromised node     → the attacker deletes them → blind
Logs shipped to append-only store → immutable → you have the attack timeline
```

## From data lake to detection

Collecting everything and not looking at it is the most common failure: an expensive data lake that is only useful
afterwards, for the post-mortem. The value is in **detection**: rules that turn logs into alerts
*while* the attack is happening.

- **Rule-based**: patterns of known techniques, ideally mapped to **MITRE ATT&CK** ("access to
  a secret followed by an unusual outbound connection").
- **Anomaly-based**: deviations from learned normal behaviour.
- **Correlation**: joining weak signals from different sources into a strong one — an auth failure
  *plus* an exec in the pod *plus* a connection to an unknown IP tell a story that no
  single event tells.

## Less noise, more signal

The law of [runtime security]({{< relref "post/runtime-security-falco" >}}) applies here: useless
alerts train the team to ignore them. A detection has to be *tuned* — suppression of the known, sensible
thresholds, enrichment with context (which service, which environment, which owner) — so that every
alert that arrives is worth looking at. An ignored detection is worse than none, because it gives
the illusion of seeing.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> with the observability we already have for debugging (metrics, logs, traces), why do we need a separate "security" logging stream? Isn't it the same data?</summary>
<p>They partly overlap, but their requirements are so different on three axes that treating them as a single
stream compromises both purposes. First axis, integrity and trust. Observability for
debugging is optimised for convenience and cost: logs live close to the workloads, are writable, often with
short retention and broad access because developers need them to work. Security logs have
the opposite requirement: they must be tamper-proof, because their adversarial user is precisely
whoever has compromised the system and wants to erase the tracks. A debug log the attacker can alter
is useless as evidence; a security log must live in an append-only store that the compromised workload
cannot touch. Second axis, content. Observability captures what you need to understand <em>why the
system is slow or broken</em>: latencies, queues, stack traces. Detection needs events that
debugging often doesn't collect at all — who read which secret, who did exec in which pod, which
RBAC rules changed, which gate exceptions were used — and they must be recorded even when everything
"works", because a successful attack often breaks nothing. Third axis, retention and compliance.
An incident is sometimes discovered weeks or months later: security logs have to survive much longer than
operational logs, often because of regulatory obligations, with retention guarantees that observability doesn't have.
That said, it doesn't mean building two infrastructures that ignore each other: observability data is
a valuable <em>source</em> for detection (an unusual spike in errors can be an attack), and many
platforms share the collection pipes. The point is that security logs add requirements —
immutability, specific audit events, long retention, restricted access — that observability alone
does not satisfy. You can share the collection, you can't share the guarantees: a debug data lake
reused as a source of forensic evidence leaves you exposed exactly when the attacker has done their
job.</p>
</details>
{{< /rawhtml >}}

## Conclusion

You can't respond to what you can't see: cluster audit logs, pipeline logs, runtime events and
application logs, shipped out to a tamper-proof store, turned into detections that are
correlated and tuned against noise. Logging is the memory, detection is the alarm. But an alarm
without a response procedure is just a sound in the void. What to do *when* the detection fires is
incident response, the next chapter.
