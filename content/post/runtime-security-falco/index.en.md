---
title: "Runtime security: seeing the attack as it happens"
description: "Prevention fails sooner or later: something gets through. Runtime security watches the real behaviour of containers (an unexpected shell, a suspicious connection, a modified system file) and alerts or blocks in real time. Falco, eBPF and the expected behaviour model."
slug: "runtime-security-falco"
date: 2026-07-21T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - Runtime Security
    - eBPF
keywords:
    - runtime security
    - Falco
    - eBPF
    - detection
    - anomaly
image: "cover-en.jpg"
toc: true
links:
  - title: "Falco"
    description: "The CNCF project for container runtime security."
    website: https://falco.org/
  - title: "Falco Rules"
    description: "Falco's behavioural detection rules."
    website: https://falco.org/docs/rules/
---

## Why it matters

Every control seen so far is *preventive*: it tries to stop a defect from being born or a non-compliant
workload from starting. But prevention on its own is a bet you lose sooner or later: a zero-day CVE, a missed
configuration, a stolen credential. **Runtime security** accepts this reality and adds the other half: *watch
the real behaviour* of running containers and react when something strays from normal. It relies on
[eBPF]({{< relref "post/ebpf-network-security" >}}) to see inside the kernel without modifying the apps.

## The idea: expected behaviour

A container has predictable, narrow behaviour: a web server listens on one port, reads certain files, talks
to certain services. Everything else is suspicious.

```mermaid
flowchart TD
    OBS[eBPF watches in the kernel:<br/>syscall, exec, network, files] --> ENG[Rule engine<br/>Falco]
    ENG --> N{Expected<br/>behaviour?}
    N -->|yes| OK[Normal]
    N -->|no| AL["ALERT:<br/>shell in a web container,<br/>connection to unknown IP,<br/>write to /etc"]
    AL --> ACT[Notify; with other<br/>tools, isolate]
    style AL fill:#fde2e4,stroke:#e63946
```

Unlike signature-based antivirus, modern runtime security reasons about **behaviour**: not "I recognise this
malware", but "this container is doing something a container of that kind shouldn't do".

## What Falco detects

**Falco**, the CNCF standard, watches syscalls via eBPF and evaluates them against rules. Typical signs of
compromise:

```text {hl_lines=[2,3]}
Examples of behavioural rules:
  - shell started inside a container              ← almost never legitimate in prod
  - process reading /etc/shadow                   ← attempted credential theft
  - outbound connection to an unexpected IP       ← possible C2 / exfiltration
  - write to a system directory                   ← binary tampering
  - suspicious mount or access to the Docker socket ← escape attempt
```

Many of these are exactly what a [distroless]({{< relref "post/container-image-security" >}}) image makes
*impossible* (no shell) or that [hardening]({{< relref "post/kubernetes-hardening" >}}) makes *hard*.
Prevention reduces what Falco has to see, and Falco catches what prevention didn't stop. Defence in depth.

## Alert or block?

Two modes, with a trade-off:

- **Detect (alert)**: reports the anomaly to whoever responds. No risk of blocking legitimate traffic, but it
  needs someone (or some automation) to react quickly.
- **Enforce (block/isolate)**: stops the process or isolates the pod automatically. Immediate reaction, but a
  false positive can interrupt a service.

Careful: **Falco alone alerts, it doesn't block**. To react you need an extra component, such as Falco Talon,
which acts after the alert. Tools like Tetragon can instead stop the operation directly in the kernel.

Common practice: start in detect to *learn* normal behaviour and tune the rules, reducing false positives, and
move to enforce only for high-confidence anomalies. The alerts feed
[detection and the SIEM]({{< relref "post/siem-log-correlation" >}}) and trigger
[incident response]({{< relref "post/incident-response-devsecops" >}}).

## Noise is the real enemy

Like any detection, runtime security lives or dies on false positives. A thousand alerts a day equal zero
alerts: nobody looks at them. The real work isn't installing Falco, it's *tuning* the rules to the real
behaviour of your own workloads, suppressing known noise and keeping only actionable signals. An ignored
detection is worse than no detection, because it gives a false sense of coverage.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I've already done serious prevention (distroless images, hardening, admission control, network policies), what does runtime security really add? Shouldn't everything already be blocked?</summary>
<p>Prevention answers the question "can it happen?" and you've reduced that a lot; runtime security answers a
different question, "<em>is</em> it happening?", and no amount of prevention makes it redundant, for three
reasons. First, prevention has a horizon: it knows the defects and bad configurations <em>known today</em>. A
zero-day in your application, an exploit chain no policy foresaw, a legitimate credential stolen and used in a
legitimate-but-malicious way: all of this gets past preventive controls precisely because it breaks no known
rule. Runtime security doesn't ask "is this allowed?" but "is this <em>normal</em> for this container?", and
anomalous behaviour is anomalous even if technically allowed. Second, prevention can have holes you don't
know about: an admission policy with a forgotten exception, a legacy namespace not yet hardened, a workload
with a temporary waiver turned permanent. Runtime security is the net that sees what <em>actually</em>
happens, regardless of what you thought you had blocked, and often that's where you find out a preventive
control wasn't active where you thought. Third, and decisive: prevention leaves no <em>testimony</em>. If an
attack succeeds despite everything, without runtime observation you don't know: you have no alert, no
timeline, no evidence to understand what was touched. Runtime security is what turns a silent, open-ended
compromise into a detected, bounded, investigable incident. The point isn't that prevention is weak: the
stronger it is, the less noise detection has to handle and the more meaningful each alert is. The two work
together: prevention reduces surface and volume, detection covers the inevitable residue and gives you eyes on
what prevention didn't see. Serious security doesn't choose between "preventing" and "detecting": it does
both because they fail in different ways.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

Runtime security accepts that prevention will give way sooner or later: it watches real behaviour via eBPF,
flags the unexpected shell and the suspicious connection, alerts or blocks, and provides the testimony that
prevention doesn't leave. It lives and dies on false positive tuning. Among the most sensitive behaviours is
access to secrets: how containers get credentials in a cluster, without leaving them in the clear, is the next
chapter.
