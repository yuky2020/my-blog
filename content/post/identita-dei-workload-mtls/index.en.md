---
title: "Workload identity with mTLS"
description: "Users aren't the only ones who need to authenticate: services do too. Mutual TLS gives every workload a cryptographic identity and encrypts traffic between services. How Zero Trust extends to east-west traffic."
slug: "identita-dei-workload-mtls"
date: 2026-07-28T09:00:00+02:00
lastmod: 2026-07-28T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - TLS
    - Network Security
keywords:
    - mTLS
    - workload identity
    - identità dei servizi
    - traffico est-ovest
image: "cover-en.jpg"
toc: true
links:
  - title: "RFC 8446 — TLS 1.3"
    description: The TLS 1.3 standard, including client authentication.
    website: https://www.rfc-editor.org/rfc/rfc8446
---

## Why it matters

We've given a [strong identity]({{< relref "post/identita-il-nuovo-perimetro" >}}) to users and
[devices]({{< relref "post/device-trust-e-posture" >}}). But in a microservices architecture most traffic
is **between services** (east-west), with no user involved. "Assume breach" applies here too: if an
attacker gets into the internal network, what stops their process from pretending to be the payment
service? The Zero Trust answer is to give every **workload** a cryptographic identity and authenticate
every connection between services with **mutual TLS (mTLS)**.

> This chapter places mTLS within Zero Trust. For how the handshake works in detail, the configuration
> and the comparison with API keys, see the deep dive
> [mTLS: authenticating services, not just servers]({{< relref "post/mtls-service-to-service" >}}).

## From ordinary TLS to mTLS

In ordinary TLS only the server proves its identity; the client stays anonymous. Between services that
isn't enough: both need to know for certain who the other is.

```mermaid
flowchart LR
    subgraph N["Ordinary TLS"]
        c1[Service A] -->|verifies server cert| s1[Service B]
        s1 -.A anonymous.-> c1
    end
    subgraph M["mTLS (Zero Trust)"]
        c2[Service A] -->|A's cert| s2[Service B]
        s2 -->|B's cert| c2
        c2 <-.both proven.-> s2
    end
```

In mTLS each service presents a certificate; the connection is established only if **both** identities are
valid. Identity is mutual and proven at the transport level, before any application data.

## Identity, not address (again)

mTLS is the cryptographic complement of
[microsegmentation]({{< relref "post/microsegmentazione-nello-zero-trust" >}}): network policy says *who
may talk to whom*, mTLS **proves** that it really is that who. The service's identity lives in the
certificate (in the Subject or a SAN), not in the IP:

```text {hl_lines=[2]}
# the caller's identity is in the certificate, not in the IP
SAN: spiffe://azienda/ns/pagamenti/sa/servizio-ordini
```

This form of identity, a URI that describes the service, is the SPIFFE standard, the topic of the [next
chapter]({{< relref "post/spiffe-e-spire" >}}).

## Why a certificate beats an API key

The traditional way to authenticate services is an **API key**: a shared secret string. But a key is a
reusable secret: whoever steals it becomes the service, and it stays valid until someone notices. A
certificate ties the identity to a **private key** that never leaves the service; only a signature travels
on the wire, never the secret. And it has an expiry date, so a theft has a short life. It's the same logic
as [passkeys]({{< relref "post/mfa-resistente-al-phishing" >}}) for users, applied to services.

## Short-lived certificates

In Zero Trust, workload certificates are **short-lived** (hours, not years): a compromised certificate soon
stops being valid, and continuous rotation reduces the damage. This makes manual management impractical,
which is exactly why mTLS at scale lives inside a
[service mesh]({{< relref "post/service-mesh-e-zero-trust" >}}) or a system like
[SPIRE]({{< relref "post/spiffe-e-spire" >}}), which issue and rotate certificates automatically.

## Lab

With a test CA and two services (or `openssl s_server`/`s_client`), as in the dedicated deep dive:

1. Create a CA, a "server" certificate and a "client" one, all signed by the CA.
2. Start the server with mandatory client certificate verification.
3. Connect without a certificate (it must fail), then with one (it must succeed and show the identity).
4. Try a certificate signed by another CA: it must be rejected.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if the services already run in a private cluster, isn't encrypting and authenticating everything with mTLS expensive paranoia?</summary>
<p>It's the same objection as "the internal network is trusted", and Zero Trust exists precisely to take it
apart. "Inside the cluster" doesn't mean "trusted": if an attacker compromises a single pod or gets onto
the internal network, without mTLS they can read the traffic between services and impersonate one, because
nothing verifies east-west identities. mTLS makes that traffic unreadable and every call authenticated:
even someone inside can neither listen nor pretend to be another service. On cost: done by hand it really
would be unsustainable, generating and rotating certificates for dozens of services, and that's why you
don't do it by hand. A <a href="/p/service-mesh-e-zero-trust/">service mesh</a> makes it transparent to
the application: the services don't even know they're speaking mTLS, the sidecar does it. The expensive
paranoia is the alternative: finding out after the fact that an intruder has been listening to and
impersonating services for months on an internal network we thought was trusted.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Zero Trust extends strong identity to services: every workload has a certificate, every east-west
connection is mutually authenticated and encrypted with mTLS, and identity lives in the certificate, not
in the IP. It's the cryptographic complement of microsegmentation, and it requires short-lived
certificates managed automatically. Who assigns and rotates those identities at scale? That's the job of
SPIFFE and SPIRE, the next chapter.
