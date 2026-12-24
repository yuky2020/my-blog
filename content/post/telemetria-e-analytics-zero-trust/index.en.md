---
title: "Telemetry and analytics: the nervous system of Zero Trust"
description: "You cannot verify what you cannot see. Zero Trust produces and collects signals from identity, devices, network and workloads, and correlates them to feed decisions and detect anomalies. How telemetry closes the loop."
slug: "telemetria-e-analytics-zero-trust"
date: 2026-09-01T09:00:00+02:00
lastmod: 2026-09-01T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Network Security
    - Network Observability
keywords:
    - telemetria
    - analytics
    - SIEM
    - UEBA
    - osservabilità Zero Trust
image: "cover-en.jpg"
toc: true
links:
  - title: "NIST SP 800-207 — Continuous Monitoring"
    description: "Continuous monitoring as a component of the Zero Trust architecture."
    website: https://csrc.nist.gov/pubs/sp/800/207/final
  - title: "MITRE ATT&CK"
    description: "The framework of tactics and techniques used to guide detection."
    website: https://attack.mitre.org/
---

## Why it matters

[Adaptive access]({{< relref "post/verifica-continua-e-accesso-adattivo" >}}) decides based on
risk; but risk is an empty word without **data** to measure it. "Never trust,
always verify" implies an often ignored corollary: **always see**. Zero Trust produces
a river of signals (every decision of the [PDP]({{< relref "post/pdp-pep-il-motore-delle-policy" >}}),
every [mTLS]({{< relref "post/identita-dei-workload-mtls" >}}) handshake, every change in
[posture]({{< relref "post/device-trust-e-posture" >}})) and telemetry is the nervous system that
collects them, correlates them and sends them back into decisions. Without it, Zero Trust is blind.

## The loop closes

```mermaid
flowchart LR
    DEC[PDP decisions] --> T[(Telemetry)]
    NET[Network flows] --> T
    DEV[Device posture] --> T
    ID[Identity events] --> T
    T --> AN[Analytics / correlation]
    AN --> RISK[Risk score]
    RISK -->|feeds| DEC
    AN --> ALERT[Alerts / response]
    style T fill:#fde2e4,stroke:#e63946
```

It is a **feedback loop**: decisions produce signals, signals feed the risk
analysis, risk drives the next decisions. Zero Trust is not a static barrier but a
system that watches itself and corrects itself.

## What to collect

The signals that matter cross every level of the series:

| Source | Signals |
|---|---|
| Identity / IdP | logins, step-ups, failures, JIT grants |
| Devices | posture changes, compliance, EDR |
| Network | east-west flows, connections denied by microsegmentation |
| Workload / mesh | service-to-service calls, denied authorisations, latencies |
| PDP | every allow/deny decision and why |

The key is **normalisation** (the same concept as in the
[SIEM]({{< relref "post/siem-log-correlation" >}})): making signals from different sources comparable,
so you can ask for "everything about this identity" and see identity, device, network
and workload together.

## From collection to correlation

Raw telemetry is noise; the value is in **correlation**. A successful login is normal; a
login from a new country, followed by a JIT grant on a critical system, followed by an
anomalous volume of traffic to the outside, is a story. It is the same work as the
[SIEM]({{< relref "post/siem-log-correlation" >}}), fed here by the rich signals of Zero
Trust, and often enriched by **UEBA** (User and Entity Behavior Analytics): models that learn the
normal behaviour of each identity and flag deviations.

## The double use of data

Telemetry serves two purposes, both essential:

1. **In real time**: it feeds the risk score of
   [continuous verification]({{< relref "post/verifica-continua-e-accesso-adattivo" >}}). A sign of
   compromise restricts access **now**.
2. **In analysis / forensics**: reconstructing what happened, measuring coverage against
   ATT&CK, refining policies. "What accesses did this identity make in the last 24 hours,
   anywhere?" is a question Zero Trust must be able to answer.

## The risk to avoid: collecting without looking

The anti-pattern is piling up logs that nobody reads: storage cost and false security. Telemetry
has value only if it **closes the loop**: if signals go back to influence decisions and
alerts get handled. A few correlated, actionable signals beat terabytes of inert logs. The
SIEM warning applies here: an ignored alert is worse than no alert.

## Lab

With a lab observability/SIEM stack (Wazuh, or Elastic/OpenSearch + Grafana):

1. Funnel into a collector the logs of an [IdP]({{< relref "post/identita-il-nuovo-perimetro" >}})
   (Keycloak), of [OPA]({{< relref "post/policy-as-code-con-opa" >}}) decisions, and of network
   flows.
2. Normalise the common fields (identity, IP, resource) and check that you can search by identity
   across all sources.
3. Write an "anomalous access" correlation rule (new country + JIT elevation + unusual
   volume).
4. Connect the output to a risk signal that changes an adaptive access policy.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> doesn't collecting telemetry on every access, device and behaviour turn Zero Trust into mass surveillance of employees?</summary>
<p>It is a real tension and it has to be addressed through design, not ignored. Zero Trust telemetry aims
at <em>security decisions</em>, not productivity monitoring, and the difference is built with
concrete choices: collect the signals needed to assess access risk (from where, with which
device, to which resource) and not the content of the work; minimise and pseudonymise where
possible; define limited retention; and above all be transparent with people about what is
collected and why. There is also a legal constraint (GDPR and labour law require proportionality
and purpose limitation) that must be respected by design, not worked around. The ethical point is that the purpose is to protect
the organisation <em>and</em> the people from compromise, not to measure how much they work: telemetry
that slides into the latter loses employees' trust and, with it, the cooperation it
depends on. Seeing everything security needs does not mean seeing everything: minimisation is itself
a Zero Trust principle applied to the data we collect on ourselves.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Telemetry is the nervous system of Zero Trust: it collects and correlates the signals of identity,
devices, network and workloads, uses them in real time for risk and in analysis for forensics and
refinement. It closes the loop between decision and signal, turning the model from a static barrier
into a system that watches itself. From here on we extend Zero Trust beyond the internal network: the next
chapter takes it into the cloud.
