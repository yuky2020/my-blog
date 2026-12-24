---
title: "ZTNA: access beyond the VPN"
description: "A VPN puts you inside the network and lets you move around. ZTNA does the opposite: it gives you access to the single application, never to the network, verifying identity and device on every request. How it works and why it replaces the VPN."
slug: "ztna-oltre-la-vpn"
date: 2026-06-30T09:00:00+02:00
lastmod: 2026-06-30T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Network Security
    - VPN
keywords:
    - ZTNA
    - Zero Trust Network Access
    - VPN
    - identity-aware proxy
    - BeyondCorp
image: "cover-en.jpg"
toc: true
links:
  - title: "Google BeyondCorp — Access Proxy"
    description: "The identity-aware proxy that made the ZTNA model popular."
    website: https://cloud.google.com/beyondcorp
  - title: "NIST SP 800-207 — Deployment Scenarios"
    description: "The resource access scenarios according to Zero Trust."
    website: https://csrc.nist.gov/pubs/sp/800/207/final
---

## Why it matters

The VPN has been the way to give remote access for twenty years, and it's the perfect Zero Trust
anti-pattern: you authenticate once at the entrance and then you're **inside the network**, free to
move around, exactly the [castle-and-moat]({{< relref "post/oltre-il-perimetro" >}}) model we want to
get past. **ZTNA (Zero Trust Network Access)** flips the logic: it doesn't give you the network, it
gives you **the single application**, and verifies identity and device on every request. It's the PEP
for remote access.

## VPN versus ZTNA

```mermaid
flowchart TD
    subgraph V["VPN"]
        u1[Remote user] -->|tunnel| net[Internal network]
        net --> app1[App A]
        net --> app2[App B]
        net --> db[(DB)]
        u1 -.sees the whole network.-> db
    end
    subgraph Z["ZTNA"]
        u2[Remote user] -->|per-app verification| br[Broker / proxy]
        br -->|only if authorised| zapp[App A]
        u2 -.sees neither the network nor App B.-> zapp
    end
    style V fill:#fde2e4,stroke:#e63946
```

With a VPN, the remote user gets an address on the internal network and can reach anything that isn't
blocked. With ZTNA, the user reaches **only** the application they're authorised for, and the other
resources **don't exist** for them: they can't see them, can't scan them, can't move laterally.

## The components

- **Broker / trust engine** (the PDP): verifies identity (from the [IdP]({{< relref "post/identita-il-nuovo-perimetro" >}})),
  [device]({{< relref "post/device-trust-e-posture" >}}) posture and context, and decides.
- **Connector / gateway** (the PEP): sits in front of the application and establishes the connection only
  after the broker's OK. Often the app isn't exposed to the Internet at all: it's the connector that
  starts the outbound connection to the broker.
- **Client** (on the endpoint) or **clientless** access via browser for web apps.

## Two models: service-initiated and endpoint-initiated

- **Service-initiated**: the connector next to the app opens an outbound connection to the broker; the
  app has no ports open to the Internet. The attacker can't even **see** the application, let alone
  attack it. It's the stronger model.
- **Endpoint-initiated**: a client on the endpoint routes traffic to the broker. More like a per-app
  VPN, useful when you don't control the application side.

## The difference that counts: invisible surface

The most underrated advantage of ZTNA isn't granularity, it's **invisibility**. With the
service-initiated model the applications have no reachable public addresses: they vanish from the
Internet. You can't attack what you can't reach. The VPN, on the other hand, is itself an exposed
service, and VPN gateway vulnerabilities are among the most exploited ways in of all.

## Continuous micro-authorisation

ZTNA doesn't decide only once. On every request (or at intervals) it re-evaluates: is the identity
still valid? Is the device still compliant? Has the risk changed? It's
[continuous verification]({{< relref "post/verifica-continua-e-accesso-adattivo" >}}) applied to remote
access. If the laptop's posture worsens mid-session, access can narrow without waiting for the next
login.

## Lab

With an open source ZTNA (e.g. Pomerium, or an identity-aware proxy in front of an app):

1. Put an identity-aware proxy in front of a test web app, integrated with an
   [IdP]({{< relref "post/identita-il-nuovo-perimetro" >}}).
2. Verify that access requires authentication **for that app**, not a network login.
3. Make the app unreachable directly (only through the proxy) and confirm that it doesn't respond
   without going through the proxy.
4. Add a group authorisation rule and try an authorised user and an unauthorised one.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> some things (SSH, remote desktop, legacy apps) need real network access, not just HTTP. Is ZTNA enough to replace the VPN completely?</summary>
<p>Largely yes, but with honesty about the edge cases. ZTNA isn't only for the web: modern brokers handle
arbitrary TCP and UDP, so SSH, RDP and many legacy apps go through, still per resource and not per
network. The real dividing line isn't the protocol but the <em>granularity</em>: ZTNA gives access to
"this host on this port for this identity", not to a whole segment. There remain scenarios where you
really need broad network connectivity (appliance administration, protocols that discover peers by
broadcast, some industrial environments) where a tunnel is still the practical choice; but it's a
restricted, authenticated tunnel, not the old VPN that drops you onto the flat network. The realistic
goal isn't "zero tunnels", it's "no implicit network access": every route, even a layer 3 one, comes from
an identity-based decision, and the exceptions are few, restricted and monitored.</p>
</details>
{{< /rawhtml >}}

## Conclusion

ZTNA replaces the VPN by turning its principle upside down: access not to the network but to the single
application, verified on every request and, in the best model, with resources completely invisible from
the Internet. It's the PEP of remote access. When this logic merges with cloud-delivered network
security, SASE is born: the next chapter.
