---
title: "Threat detection in the cloud"
description: "Raw logs don't warn you about anything: you need something that reads them and recognises threats. Managed detection services analyse audit trails, traffic and behaviour to flag anomalies: unusual logins, privilege escalation, communications with malicious infrastructure. How cloud detection works, what it spots and why tuning matters more than rules."
slug: "threat-detection-cloud"
date: 2026-09-08T09:00:00+02:00
lastmod: 2026-09-08T09:00:00+02:00
categories:
    - Cloud
tags:
    - Cloud
    - Detection
    - Threat
keywords:
    - threat detection
    - GuardDuty
    - anomaly detection
    - detection cloud
image: "cover-en.jpg"
toc: true
links:
  - title: "AWS GuardDuty"
    description: "Managed threat detection from logs, DNS and VPC traffic."
    website: https://docs.aws.amazon.com/guardduty/latest/ug/
  - title: "MITRE ATT&CK — Cloud Matrix"
    description: "Attack tactics and techniques specific to cloud environments."
    website: https://attack.mitre.org/matrices/enterprise/cloud/
---

## Why it matters

The [audit trail]({{< relref "post/logging-e-audit-trail" >}}) records everything, but recording is not
detecting. In a stream of thousands of events per minute, the single malicious action is a needle in a
haystack that no human will find by eye. **Threat detection** is what reads that stream
continuously and raises its hand when it sees something suspicious, turning logs from a passive
archive into an active alarm.

## Managed detection: what it analyses

```mermaid
flowchart LR
    AT[(Audit trail)] --> D[Detection service]
    DNS[DNS logs] --> D
    NET[Network flow logs] --> D
    D -->|correlates and scores| F{Anomaly or<br/>known pattern?}
    F -->|yes| AL[Alert with severity]
    F -->|no| OK[Silence]
    style D fill:#fde2e4,stroke:#e63946
```

Managed services (AWS GuardDuty, Microsoft Defender for Cloud, GCP Security Command Center) cross
several sources (audit trail, DNS queries, network flow logs, threat intelligence) and apply two
approaches: **signatures** of known behaviours (communication with a known command-and-control IP,
cryptocurrency mining) and **anomalies** against the baseline (an identity that suddenly acts
from a never-seen country, at an unusual time, with APIs never used before).

## What it really detects

```text {hl_lines=[2,4,6]}
Typical cloud findings:
  - credentials used from an unusual IP / country (possible key theft)
  - privilege escalation (an identity granting itself admin permissions)
  - reconnaissance (massive enumeration of resources, buckets, roles)
  - exfiltration (anomalous download of large volumes from storage)
  - communication with known malicious infrastructure (C2, mining)
```

Notice the thread: many of these are the signs of the cloud attack phases described by **MITRE ATT&CK**:
initial access, persistence, escalation, lateral movement, exfiltration. Detection looks for
exactly these footprints.

## The real problem: noise

Turning detection on is easy; making it *useful* is the work. Too many low-priority alerts and the team
stops looking at them: **alert fatigue**, which makes you ignore precisely the real one. The
value is in **tuning**: suppressing known false positives, raising the priority of what touches critical
resources, and automatically routing serious alerts to where someone (or something) actually reacts. An
alert nobody reads is not detection, it is just another log.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I enable a managed detection service, haven't I already solved the problem? Why insist on tuning: shouldn't it work "out of the box" since the provider manages it?</summary>
<p>It works out of the box in the sense that it immediately starts producing technically correct
findings. But "produces findings" and "improves your security" are two different things, and the bridge between them
is exactly the work the provider cannot do for you. The service can recognise
anomalous behaviour, but it does not know <em>what is normal and important to you</em>: it does not know that the nightly
backup job reading large volumes is legitimate, that the pipeline enumerating resources is just
taking inventory, that that IP range is your office. Without tuning, these generate alerts, mix
with the real ones, and the team, swamped, starts ignoring all of them: that is alert fatigue, and it turns
an excellent detection system into expensive noise. The provider manages the <em>engine</em> (rules,
threat intelligence, analysis), which is a lot and saves you from building it; but <em>relevance</em>
(which alerts count, where to route them, what to suppress, what to escalate) depends on your environment and
your priorities, which only you know. On top of that, detection is the <em>start</em> of a process, not the
end: an alert that does not lead to an action (investigate, contain, respond) is useless. Tuning and
integration with response are what close the circle. "Enabled and forgotten" gives you the false
security of being covered while real alerts drown in the noise; "enabled and looked after" really does
warn you when it counts.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Threat detection reads the stream of logs, traffic and DNS to recognise signatures and anomalies (credential
theft, escalation, reconnaissance, exfiltration), but its real value depends on tuning that
cuts the noise and routes what counts. Detection finds *active* threats; there is, though, another
question, a preventive one: is my configuration secure *before* someone attacks it? That is the topic of
[security posture and CSPM]({{< relref "post/cspm-postura-sicurezza" >}}), the next chapter.
