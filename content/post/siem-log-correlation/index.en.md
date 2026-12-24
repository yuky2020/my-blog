---
title: "SIEM and correlation: from scattered logs to the alert that counts"
description: "An IDS sees a packet, a firewall a connection, a server a login: nobody sees the whole attack. A SIEM collects all the logs, normalises them and correlates them, turning a thousand harmless events into a single alert that makes sense."
slug: "siem-log-correlation"
date: 2026-09-12T09:00:00+02:00
lastmod: 2026-09-12T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - IDS/IPS
    - Network Observability
keywords:
    - SIEM
    - correlazione log
    - detection engineering
    - Sigma
    - blue team
image: "cover-en.jpg"
toc: true
links:
  - title: "MITRE ATT&CK"
    description: "The knowledge base of attack tactics and techniques, used to guide detection rules."
    website: https://attack.mitre.org/
  - title: "Sigma — generic signature format"
    description: "The open format for writing detection rules portable across different SIEMs."
    website: https://github.com/SigmaHQ/sigma
---

## Why it matters

Every security component sees a fragment. The [Suricata IDS]({{< relref "post/ids-ips-suricata" >}})
sees a suspicious packet; the [firewall]({{< relref "post/stateful-firewalls-nftables" >}}) sees a
blocked connection; the server sees a failed login; DNS sees a strange query. Taken alone,
every event is noise. The real attack lives **in the relationship** between these fragments: a login from an
unusual country, *followed* by a connection to a never-seen host, *followed* by an anomalous
data transfer. The SIEM (Security Information and Event Management) is the point where all the logs
converge, are made comparable, and are correlated into stories a human being can read.

## The three phases: collect, normalise, correlate

```mermaid
flowchart LR
    F[Firewall] --> C[Collector]
    I[IDS/IPS] --> C
    S[Server / auth] --> C
    D[DNS] --> C
    C --> N["Normalisation<br/>(common schema)"]
    N --> R["Correlation engine<br/>(rules)"]
    R --> A[Prioritised alert]
    R --> St[(Searchable storage)]
```

- **Collect**: funnel heterogeneous logs (syslog, JSON, Windows events) into a single point.
- **Normalise**: map different fields onto a **common schema**. The source IP is called
  `src_ip` everywhere, not `source`, `client`, `ip.src` depending on the product. Without this step,
  correlation is impossible.
- **Correlate**: apply rules that link events from different sources over time.

Normalisation is the least flashy and most important phase: it's what lets you ask for "all
events from this IP" and get firewall, IDS and auth together.

## Why correlation changes everything

A single failed login is normal. A hundred failed logins on an account, *followed by a successful one*,
*followed* by access to sensitive data, are a successful brute force attack. None of the
three events on its own would trigger anything; their **sequence** would.

```text
rule: successful brute force
  WHEN  >= 20 "failed login" events (same account, 5 min window)
  FOLLOWED BY  1 "successful login" event (same account)
  THEN  alert priority HIGH, ATT&CK technique T1110
```

It's the difference between looking at pixels and seeing the picture. Correlation in time and by entity
(same user, same host, same IP) is the heart of a SIEM's value.

## Writing detections: Sigma and ATT&CK

Detection rules are written once and, ideally, run on different SIEMs. **Sigma** is
an open format that describes the logic in YAML, independent of the product, and gets **compiled** into
the query language of the specific SIEM.

```yaml {hl_lines=[6,7,8,9]}
title: Login riuscito dopo molti fallimenti
logsource:
  category: authentication
detection:
  failures:
    event: login_failed
    count: '>=20'
  success:
    event: login_success
  timeframe: 5m
  condition: failures followed by success
level: high
tags:
  - attack.credential_access
  - attack.t1110        # Brute Force
```

Tying every rule to a **MITRE ATT&CK** technique (here `T1110`) gives two advantages: a shared
language between whoever writes and whoever responds, and a **coverage** map: which attack techniques
you can detect and which you can't.

## The real enemy: false positives

A SIEM that shouts at every event becomes noise nobody looks at, and that's how real attacks
slip by unnoticed, buried under a thousand harmless alerts. The ongoing work of a SIEM isn't
writing rules, but **refining** the ones you have: reducing false positives with context
(allowlists of known hosts, thresholds tuned on real traffic, enrichment with threat intelligence).
A rule that generates 500 alerts a day, 2 of them real, is worse than no rule: it trains
the analyst to ignore it.

## Lab

With a lab SIEM stack (Wazuh, or Elastic Security, or a simple Loki/OpenSearch):

1. Funnel the logs from a firewall (nftables), from Suricata and from authentication (auth.log) into a
   single collector.
2. Check the normalisation: search for an IP and make sure you see events from all three
   sources with consistent fields.
3. Write a "successful brute force" correlation rule like the one above.
4. Simulate the attack (many failed logins with Hydra in the lab, then a successful one) and check
   that **only one** correlated alert fires, not twenty.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I already have an IDS that generates alerts, why add a SIEM on top?</summary>
<p>Because the IDS only sees the network, and only one event at a time. Suricata tells you "suspicious packet
from X": it doesn't know whether that packet arrived <em>after</em> an anomalous login, or whether the same X is also
failing authentications on another server. The SIEM exists precisely to join the network view of
the IDS with the host, authentication and application view, and to <em>relate</em> events
that no single probe can connect. It also concentrates forensic search in one place ("what did
this IP do in the last 24 hours, anywhere?") and the measurement of coverage against ATT&CK.
The IDS is an excellent source <em>for</em> the SIEM, not a replacement for it: one sees packets,
the other sees the story.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A SIEM turns scattered, incomparable logs into a single and above all correlated view: it's the
place where the fragments seen by IDS, firewall, server and DNS become the story of an attack. The
three phases (collect, normalise, correlate) culminate in the point that counts: linking harmless
events into an alert that makes sense. The Sigma format and the ATT&CK map make detections
portable and measurable; and the endless work is keeping false positives low, because an ignored
alert is worse than no alert.
