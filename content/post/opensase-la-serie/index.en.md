---
title: "Inside OpenSASE: the series"
description: "How you build an open source SASE: choices, dead ends and real bugs, told from inside the project. Chapter map and reading order."
slug: "opensase-la-serie"
date: 2026-12-23T12:00:00+01:00
lastmod: 2026-12-23T12:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - OpenSASE
    - Zero Trust
    - Network Security
keywords:
    - OpenSASE
    - SASE open source
    - ZTNA
    - WireGuard post-quantum
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE on GitHub"
    description: "The code, under the Apache-2.0 licence."
    website: https://github.com/yuky2020/opensase
  - title: "OpenSASE documentation"
    description: "Guides, architecture and design decisions."
    website: https://yuky2020.github.io/opensase/
---

## Why this series

A project's documentation tells you how it's built today. It almost never tells you about the bug that
forced a piece to be rebuilt, or the option that was best on paper and got rejected.

[OpenSASE](https://github.com/yuky2020/opensase) is my open source project: it connects people, sites and
servers to the Internet and to internal applications, applying the same rules everywhere. The current
version is 1.2.0. In this series I open the hood, one problem at a time. To use it there's already the
[getting started guide](https://yuky2020.github.io/opensase/getting-started/).

If the term SASE is new to you, start with [SASE]({{< relref "post/sase" >}}) and
[ZTNA: access beyond the VPN]({{< relref "post/ztna-oltre-la-vpn" >}}).

## The moving parts

```mermaid
flowchart LR
    D["Client<br/>on the device"] == "encrypted tunnel" ==> E["Edge<br/>enforces the rules"]
    E ==> I(("Internet"))
    C["Connector<br/>next to the app"] == "outbound connection" ==> E
    C ==> A[("Internal app")]
    CP["Control Plane<br/>users, keys, rules"] -. "signed rules" .-> D
    CP -. "signed rules" .-> E
    style E fill:#fde2e4,stroke:#e63946
```

- The **Client** carries the device's traffic into the tunnel.
- The **Edge** terminates the tunnels and decides what gets through.
- The **Connector** sits next to the internal applications and calls the Edge. That way there's no need
  to open inbound ports.
- The **Control Plane** manages identities, certificates and rules. User traffic doesn't pass through it.

A **tenant** is an organisation hosted on the installation, with its own users, rules and keys.

## The chapters

### First round: from the tunnel to the browser

- 01 - [Post-quantum WireGuard without touching WireGuard]({{< relref "post/opensase-wireguard-post-quantum" >}})
- 02 - [The stolen certificate that renewed itself]({{< relref "post/opensase-certificato-rubato" >}})
- 03 - [When the hotel blocks UDP: WireGuard inside TLS on 443]({{< relref "post/opensase-wireguard-tls-443" >}})
- 04 - [Kill switch: the seconds when the tunnel is gone]({{< relref "post/opensase-kill-switch" >}})
- 05 - [Publishing an internal app without opening a port]({{< relref "post/opensase-connector-ztna" >}})
- 06 - [One administrator, someone else's network: the boundaries between tenants]({{< relref "post/opensase-confini-tenant" >}})
- 07 - [Reading the site name without decrypting, and what changes with ECH]({{< relref "post/opensase-sni-ech" >}})
- 08 - [Finding an IBAN inside a PDF]({{< relref "post/opensase-dlp-pdf" >}})
- 09 - [A browser running somewhere else: pixel isolation]({{< relref "post/opensase-browser-isolato" >}})
- 10 - [A log that notices if you modify it]({{< relref "post/opensase-audit-concatenato" >}})
- 11 - [The 1.0.0 that only worked as root: release stories]({{< relref "post/opensase-solo-da-root" >}})
- 12 - [The encrypted secret that was still on disk]({{< relref "post/opensase-segreti-sul-disco" >}})
- 13 - [Five attempts, two hundred answers: the race against lockout]({{< relref "post/opensase-corsa-lockout" >}})

### Second round: rules, networks and sites

- 14 - [The rule with the typo]({{< relref "post/opensase-regole-non-linguaggio" >}})
- 15 - [Where to keep the key that can impersonate every site]({{< relref "post/opensase-chiave-ispezione" >}})
- 16 - [One connection, two sites: the request that lies]({{< relref "post/opensase-richiesta-bugiarda" >}})
- 17 - [Six million sites, eight bytes each]({{< relref "post/opensase-categorie-otto-byte" >}})
- 18 - [The antivirus that said 'clean']({{< relref "post/opensase-antivirus-busta" >}})
- 19 - [The one-day project: intrusion detection]({{< relref "post/opensase-ips-coda" >}})
- 20 - [Which country is an IP address in?]({{< relref "post/opensase-paese-indirizzo" >}})
- 21 - [The printer two metres away that the VPN can't see]({{< relref "post/opensase-stampante-tunnel" >}})
- 22 - [Asking the router only for the printer's name]({{< relref "post/opensase-nomi-locali" >}})
- 23 - [Two laptops in the same room]({{< relref "post/opensase-collegamento-diretto" >}})
- 24 - [What it costs to put a phone call inside TCP]({{< relref "post/opensase-udp-connector" >}})
- 25 - [Two offices with the very same network]({{< relref "post/opensase-sedi-stessa-rete" >}})
- 26 - [Two boxes and one question: who's in charge?]({{< relref "post/opensase-due-scatole" >}})
- 27 - [Three to go down, five to come back up]({{< relref "post/opensase-due-linee" >}})
- 28 - [The laptop that was in two cities]({{< relref "post/opensase-dove-sei" >}})
- 29 - [The laptop that answers 'I don't know']({{< relref "post/opensase-stato-dispositivo" >}})
- 30 - [Anna was here twelve minutes ago]({{< relref "post/opensase-accedi-di-nuovo" >}})
- 31 - [The signature was valid, the administrator wasn't]({{< relref "post/opensase-saml-firma" >}})
- 32 - [The file that vouched for itself]({{< relref "post/opensase-edge-senza-rete" >}})
- 33 - [Download a file and run it as administrator]({{< relref "post/opensase-aggiornamento" >}})

The project goes on, and so does the series. If a topic interests you, write it in the comments.

## What to expect

Each chapter starts from a concrete problem, shows the alternatives and gets to the code. The labs isolate
the idea in a few lines, so you can try them without installing OpenSASE.

Two warnings:

- **I'm biased.** The project is mine. That's why each chapter also says what the solution does *not*
  cover, and points to sources you can check.
- **The post-quantum part still lacks an external review.** There are tests and fuzzing, but nobody outside
  the project has yet examined the handling of sessions and keys. The request is open in
  [issue #117](https://github.com/yuky2020/opensase/issues/117), and any help is welcome.

We start with the tunnel: how to make it resistant to a quantum computer without changing a single line
of WireGuard.
