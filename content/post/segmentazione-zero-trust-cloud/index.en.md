---
title: "Segmentation and Zero Trust in the cloud"
description: "A flat network is the attacker's paradise: compromise one point and you reach everything. Segmentation breaks the network into isolated zones that talk only when they need to, and Zero Trust takes the principle all the way: no traffic is trusted just because it comes from inside. Microsegmentation, service identity and mTLS in the cloud."
slug: "segmentazione-zero-trust-cloud"
date: 2026-08-25T09:00:00+02:00
lastmod: 2026-08-25T09:00:00+02:00
categories:
    - Cloud
tags:
    - Cloud
    - Zero Trust
    - Segmentation
keywords:
    - segmentazione rete
    - microsegmentazione
    - zero trust cloud
    - mTLS
image: "cover-en.jpg"
toc: true
links:
  - title: "NIST SP 800-207 — Zero Trust Architecture"
    description: "The reference document on Zero Trust architecture."
    website: https://csrc.nist.gov/pubs/sp/800/207/final
  - title: "Google — BeyondProd"
    description: "Google's Zero Trust model for cloud-native services."
    website: https://cloud.google.com/docs/security/beyondprod
---

## Why it matters

Once [external exposure]({{< relref "post/esposizione-perimetro-cloud" >}}) is reduced, the internal
danger remains: what happens *after* an attacker gets in? In a **flat network**, where everything can talk to
everything, the answer is "reaches everywhere". Compromise a single web server and they move laterally all the way
to the database, the backups, the management systems. **Segmentation** breaks this freedom of movement;
**Zero Trust** takes it all the way, removing the very idea that "inside the network" means
"trusted".

## From the perimeter to microsegmentation

```mermaid
flowchart LR
    subgraph FLAT["Flat network"]
        A1[web] <--> A2[app]
        A2 <--> A3[(db)]
        A1 <--> A3
    end
    subgraph SEG["Microsegmented"]
        B1[web] -->|"only :8080"| B2[app]
        B2 -->|"only :5432"| B3[(db)]
        B1 -.X forbidden.-> B3
    end
    style A3 fill:#fde2e4,stroke:#e63946
    style B3 fill:#d8f3dc,stroke:#2d6a4f
```

**Microsegmentation** defines, for every service, *exactly* who it can talk to and on which
ports: in practice, applying [least privilege]({{< relref "post/principio-minimo-privilegio" >}})
to the network. The web server talks to the app, the app to the database, and nothing else: the web server can't
reach the database directly. Compromise the web tier and the attacker finds walls, not an open
road.

## The three pillars of Zero Trust

```text {hl_lines=[1,2,3]}
1. Verify explicitly    → every request authenticated and authorised, always
2. Least privilege      → access only to what's needed, for as long as needed
3. Assume breach        → design as if the attacker were already inside
```

The third point is the change of mindset: not "let's keep the bad guys out", but "let's take for granted that
someone will get in, and limit what they can do". It follows that *internal* traffic must be treated with
the same suspicion as external traffic: authenticated, encrypted, authorised request by request.

## Service identity and mTLS

In cloud-native Zero Trust, services also **authenticate each other with an identity**, rather than trusting
by IP address. The tool is **mTLS (mutual TLS)**: both ends of a connection
present a certificate and verify each other, so the traffic is both encrypted and authenticated.
**Service meshes** automate this for microservices, issuing and rotating certificates and
applying policies such as "service A may call service B, not C": microsegmentation at the
level of service identity, no longer just the network.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> microsegmenting every service, giving everything an identity, mTLS everywhere: isn't that a level of paranoia that only makes sense for banks and governments? For a normal app, isn't it a waste?</summary>
<p>It seemed so ten years ago, when it took months of manual work; today it's largely
automated and the risk/cost calculation has changed for everyone, not just for banks and governments. The underlying
reason is that <em>lateral movement</em> is the phase where an intrusion becomes a disaster: the
initial compromise (a vulnerability in a web server, a stolen credential) is often
inevitable and limited; it's what the attacker manages to reach <em>afterwards</em> that decides whether you lose
one server or the entire database. A flat network turns every small breach into total access;
segmentation contains it. You don't need to be a bank to have data you don't want to lose: you only need
customer data, secrets, backups. On the "level of paranoia": you don't have to do everything at once. Basic
microsegmentation (separating the web/app/data tiers with security groups, preventing the web from
reaching the database directly) costs very little and blocks the most common lateral path; it's the
bare minimum, not paranoia. mTLS and service meshes make sense when you have many microservices, and
there the platform gives them to you almost for free (a managed mesh configures them for you). The "assume
breach" principle isn't over-security pessimism: it's realism, because breaches happen, and the only question is
whether your architecture amplifies them or contains them. Pick a level proportionate to the value of your data:
for almost everyone, it's more than they do today, and less than they fear.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Segmentation breaks the attacker's freedom of movement, and Zero Trust removes trust
based on network position: verify explicitly, least privilege, "assume breach", all the way
to service identity and mTLS. All of this, however, assumes you can *see* what happens in your
environment: without visibility, you don't know you've been compromised or how to react. That's the topic of the
next chapters, starting with [logging and audit trails]({{< relref "post/logging-e-audit-trail" >}}).
