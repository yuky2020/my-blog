---
title: "DNS security: DNSSEC and DoH"
description: "DNS is in cleartext and trusts whoever answers: cache poisoning and interception are easy. DNSSEC authenticates answers, DoH and DoT encrypt them. Two different problems, two different solutions."
slug: "dns-security-dnssec-doh"
date: 2026-09-08T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - DNS Security
    - TLS
keywords:
    - DNSSEC
    - DNS over HTTPS
    - DoH
    - DoT
    - cache poisoning
image: "cover-en.jpg"
toc: true
links:
  - title: "RFC 9364 — DNSSEC (BCP)"
    description: "The base document that frames DNSSEC."
    website: https://www.rfc-editor.org/rfc/rfc9364
  - title: "RFC 8484 — DNS Queries over HTTPS (DoH)"
    description: "The DNS over HTTPS standard."
    website: https://www.rfc-editor.org/rfc/rfc8484
  - title: "DNSViz"
    description: "Visualises and checks a domain's DNSSEC chain of trust."
    website: https://dnsviz.net/
---

## Why it matters

In the [chapter on TLS]({{< relref "post/tls-deep-dive" >}}) we saw how to protect a
connection. But before opening it, the client asks DNS: "what is the IP of `banca.it`?". If an
attacker answers in place of the legitimate DNS (threat T7 of the
[threat model]({{< relref "post/threat-modeling-networks" >}})), they send the client to an IP they
control. TLS on that site would show a certificate error, sure, but DNS is the first
link, and too many attacks start there.

Classic DNS has two independent flaws: it does not authenticate answers (anyone can forge them)
and it does not encrypt them (anyone on the network can read them). They have to be fixed separately.

## Problem 1: authenticity (cache poisoning)

A DNS query goes out with a 16-bit transaction ID and waits for the answer. Whoever answers first
with the right ID wins, even an attacker, if they guess the ID before the real server does. The forged
answer gets **cached** by the resolver, and from then on everyone using that resolver
is sent to the wrong IP. That is **cache poisoning**.

```mermaid
sequenceDiagram
    participant C as Client
    participant R as Resolver
    participant A as Attacker
    participant S as Real DNS server
    C->>R: banca.it ?
    R->>S: banca.it ? (txid 0x3f9a)
    A-->>R: banca.it = 6.6.6.6 (guessed txid, arrives first)
    Note over R: caches the forged answer
    S->>R: banca.it = 1.2.3.4 (arrives later, dropped)
    R->>C: banca.it = 6.6.6.6
```

### The solution: DNSSEC

DNSSEC signs DNS answers with public-key cryptography. Each zone signs its own records;
the parent zone signs the key of the child, forming a **chain of trust** that starts
at the root `.`, exactly as TLS's PKI starts from the root CAs.

```mermaid
flowchart TD
    Root[". (root)"] -->|signs the key of| IT[".it"]
    IT -->|signs the key of| Dom["banca.it"]
    Dom -->|signs the records| A["A = 1.2.3.4 (RRSIG)"]
```

The resolver verifies the signatures by walking up the chain. A forged answer has no valid
signature and gets **thrown away**: cache poisoning fails because the attacker does not hold the zone's
private key.

```bash
# request the DNSSEC records and verify the signature
dig banca.it +dnssec
# the "ad" (Authenticated Data) flag in the answer means validation succeeded
dig @1.1.1.1 banca.it | grep -o 'flags:.*;'
```

Careful: DNSSEC **authenticates** but **does not encrypt**. Anyone on the network still sees which domains
you ask for. It solves problem 1, not problem 2.

## Problem 2: confidentiality (everyone reads the queries)

A classic DNS query travels over UDP, in cleartext, on port 53. Anyone on the path (the
owner of the Wi-Fi network, the provider, a man in the middle) reads the list of sites you
visit, even if you then connect over HTTPS. And they can still intercept it and answer.

### The solution: DoT and DoH

Two standards encrypt the DNS transport inside TLS:

| | DoT (DNS over TLS) | DoH (DNS over HTTPS) |
|---|---|---|
| Port | 853 (dedicated) | 443 (like web traffic) |
| Visibility | stands out from the rest of the traffic | indistinguishable from normal HTTPS |
| Blocking | easy to block (known port) | hard: blocking it blocks the web |
| Typical use | network resolvers, corporate policies | browsers, getting around censorship |

```bash
# DoT to a public resolver
kdig -d @1.1.1.1 +tls banca.it

# DoH: a DNS query inside a normal HTTPS request
curl -s -H 'accept: application/dns-json' \
  'https://1.1.1.1/dns-query?name=banca.it&type=A'
```

## The two solutions are complementary

This is the most common mistake: thinking that DoH "makes DNS secure". DoH encrypts the query to the resolver,
but if that resolver does not validate DNSSEC, it can still receive a forged answer and pass it on to you. And
DNSSEC authenticates, but leaves the query visible. The robust configuration uses **both**: a
resolver that validates DNSSEC, reached over DoT/DoH.

In the lab you build it with `unbound`:

```text {hl_lines=[3,7,8]}
server:
    tls-cert-bundle: "/etc/ssl/certs/ca-certificates.crt"
    auto-trust-anchor-file: "/var/lib/unbound/root.key"   # enables DNSSEC validation
    # ... listening on localhost ...
forward-zone:
    name: "."
    forward-tls-upstream: yes                              # forward to the upstreams over DoT
    forward-addr: 1.1.1.1@853#cloudflare-dns.com           # the name after # makes the certificate be verified
```

The first highlighted line turns on DNSSEC validation (problem 1); the others encrypt and authenticate forwarding
to the upstream with DoT (problem 2).

## Lab

In the containerlab lab, with a resolver node (`unbound`) and a client node:

1. Configure `unbound` with DNSSEC validation and a DoT upstream.
2. From the client, `dig` a DNSSEC-signed domain and check for the `ad` flag.
3. `dig` a domain with a deliberately broken signature (there are test ones, e.g.
   `dnssec-failed.org`): the resolver must answer `SERVFAIL`, not the IP.
4. Capture the traffic between resolver and upstream: with DoT it must be unreadable (TLS on 853).

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> why does a domain with broken DNSSEC give SERVFAIL and not the IP?</summary>
<p>Because validation is a binary choice: either the signature is valid, or the answer is not trusted. A
resolver that validates DNSSEC, faced with a signature that doesn't check out (expired, missing, tampered with),
has no way of knowing whether it is a configuration mistake or an attack in progress, so it treats the
answer as untrustworthy and returns <code>SERVFAIL</code>. It is "failing safe":
better no answer than a potentially forged one. The downside is that a signing mistake by the
domain operator makes the site unreachable for anyone who validates, and it has happened to
important domains.</p>
</details>
{{< /rawhtml >}}

## Conclusion

DNS has two distinct problems: authenticity and confidentiality. DNSSEC signs (problem 1), DoT/DoH
encrypt (problem 2). Confusing them leads to configurations that look secure and aren't. The
complete defence combines them: a resolver that validates DNSSEC, reached over an encrypted transport.

So far we have defended confidentiality, integrity and authenticity. The third leg of
security remains: **availability**. In the next chapter, the attack that goes after it: DDoS.

**Next in the series:** [08 · Anatomy of a DDoS]({{< relref "post/ddos-anatomy-and-mitigation" >}}) ·
[Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
