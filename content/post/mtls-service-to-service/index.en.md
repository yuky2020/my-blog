---
title: "mTLS: authenticating services, not just servers"
description: "In ordinary TLS only the server proves who it is. In mutual TLS the client presents a certificate too: that's how two services trust each other in a microservices or Zero Trust architecture."
slug: "mtls-service-to-service"
date: 2026-10-03T09:00:00+02:00
lastmod: 2026-10-03T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - TLS
    - Zero Trust
keywords:
    - mTLS
    - mutual TLS
    - certificati client
    - service mesh
    - PKI
image: "cover-en.jpg"
toc: true
links:
  - title: "RFC 8446 — TLS 1.3 (autenticazione client)"
    description: "The TLS 1.3 standard; the section on client authentication."
    website: https://www.rfc-editor.org/rfc/rfc8446#section-4.4.2
  - title: "SPIFFE / SPIRE"
    description: "A standard for giving workloads cryptographic identities, based on mTLS."
    website: https://spiffe.io/
---

## Why it matters

In the [chapter on TLS]({{< relref "post/tls-deep-dive" >}}) the server proves its identity to the
client with a certificate. The client, though, stays anonymous: TLS checks that you are talking to
`banca.it`, not that `banca.it` is talking to you. For a website that's fine: the user will
authenticate later, with a password. For two **services** talking to each other in a microservices
architecture there is no "later": service A has to know, right away and for certain, that
whoever is calling really is service B. That is mutual TLS.

## Ordinary TLS versus mTLS

```mermaid
flowchart TD
    subgraph TLS["Ordinary TLS"]
        C1[Client] -->|verifies the server cert| S1[Server]
        S1 -.anonymous client.-> C1
    end
    subgraph MTLS["mutual TLS"]
        C2[Service A] -->|presents its own cert| S2[Service B]
        S2 -->|presents its own cert| C2
        C2 <-.both verified.-> S2
    end
```

In mTLS the server sends a `CertificateRequest` message during the handshake: it asks the client
to present a certificate **in turn**. The handshake only completes if **both**
certificates are valid and signed by a CA the other side trusts. Identity is mutual and proven
at the transport layer, before a single application byte goes through.

## Where you really need it

mTLS shines where there's no human user to type a password:

- **Microservices**: dozens of services calling each other inside a cluster. mTLS gives each
  one a cryptographic identity and encrypts all internal traffic.
- **Zero Trust**: the "never trust the network" principle (see
  [Zero Trust Architecture]({{< relref "post/zero-trust-architecture" >}})) requires every
  call to be authenticated, even inside the perimeter. mTLS is the mechanism.
- **APIs between organisations**: two companies exchanging data can tie access to a
  certificate instead of an API key, which is just a string waiting to be stolen.

## The identity lives in the certificate

The difference from an API key is substantial. A key is a shared secret: whoever steals it
becomes you. A client certificate ties identity to a **private key** that never leaves the
service; only a signature travels on the wire, never the secret. And a certificate expires and can be
revoked, while a key stays valid until somebody notices.

The caller's identity is read from a certificate field, for example the Subject or a SAN:

```bash
# generate a client certificate signed by the internal CA
openssl req -new -newkey ed25519 -nodes -keyout svcA.key -out svcA.csr \
    -subj "/CN=service-a.internal"
openssl x509 -req -in svcA.csr -CA ca.crt -CAkey ca.key -out svcA.crt -days 90
```

**Short-lived** certificates (days, not years) limit the damage of a compromised key: that is the
SPIFFE/SPIRE model, which issues ephemeral identities to workloads.

## The configuration (nginx)

On the server side, turning on client certificate verification takes three directives:

```nginx {hl_lines=[4,5]}
server {
    listen 443 ssl;
    ssl_certificate     /etc/tls/server.crt;
    ssl_certificate_key /etc/tls/server.key;
    ssl_client_certificate /etc/tls/ca.crt;   # the CA that signs trusted clients
    ssl_verify_client on;                       # require and verify the client cert
    location / {
        # pass the client identity to the application
        proxy_set_header X-Client-CN $ssl_client_s_dn;
    }
}
```

The two highlighted lines turn a normal TLS server into an mTLS endpoint: `ssl_verify_client
on` rejects anyone who doesn't present a valid certificate signed by the given CA.

## The real cost: managing certificates

mTLS is powerful but it moves the problem to **certificate management**. With dozens of services and
short-lived certificates, manual issuance and rotation aren't practical. That's why mTLS
"at scale" almost always lives inside a **service mesh** (Istio, Linkerd) or a system like
SPIRE, which issue and rotate certificates automatically, transparently to the application. Without
automation, mTLS between many services becomes unmanageable, and that is the most common mistake of people adopting it.

## Lab

With a test CA and two services (or `openssl s_server`/`s_client`):

1. Create a CA, a server certificate and a client certificate, all signed by the CA.
2. Start the server with `ssl_verify_client on`.
3. Connect **without** a client certificate: it must fail.
4. Connect **with** the client certificate: it must succeed, and the server must see the CN.
5. Try a certificate signed by a different CA: it must be rejected.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if traffic between microservices is already inside a private cluster, why encrypt and authenticate it with mTLS?</summary>
<p>Because "inside the cluster" doesn't mean "trusted". That is exactly the assumption the
<a href="/p/zero-trust-architecture/">Zero Trust model</a> takes apart: if an attacker compromises a
single pod or gets into the internal network (think of the ARP spoofing in
<a href="/p/layer2-attacks-arp-spoofing/">chapter 02</a>), without mTLS they can read the traffic between
services and impersonate one of them, because nothing checks identities. mTLS makes that traffic unreadable and
every call authenticated: even someone who gets into the network can neither listen nor pretend to be another
service. The flat, trusted network is exactly what we no longer want to take for granted.</p>
</details>
{{< /rawhtml >}}

## Conclusion

mTLS extends TLS from server-only authentication to mutual authentication: both sides prove
who they are with a certificate. It is how services trust each other without relying on the
network, and the building block of Zero Trust architecture. The price is certificate management, which
at scale needs automation (a service mesh or SPIRE), otherwise the cure becomes more
of a burden than the disease.
