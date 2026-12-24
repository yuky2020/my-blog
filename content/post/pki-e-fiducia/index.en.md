---
title: "PKI and the chain of trust"
description: "A public key without an identity is useless: how do you know it really belongs to your bank? PKI binds keys to identities through certificates signed by trusted authorities, in a chain that goes back to a few roots. How validation works, why revocation is the weak point and how Certificate Transparency helps."
slug: "pki-e-fiducia"
date: 2026-09-29T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Cryptography
tags:
    - Cryptography
    - PKI
    - Certificates
keywords:
    - PKI
    - certificati X.509
    - certificate authority
    - catena di fiducia
    - revoca
image: "cover-en.jpg"
toc: true
links:
  - title: "X.509 — RFC 5280"
    description: "The standard for public key certificates and their validation."
    website: https://www.rfc-editor.org/rfc/rfc5280
  - title: "Let's Encrypt"
    description: "The CA that made TLS certificates free and automatic."
    website: https://letsencrypt.org/
---

## Why it matters

Two chapters left the same question open: [asymmetric cryptography]({{< relref "post/crittografia-asimmetrica" >}})
and [signatures]({{< relref "post/firme-digitali" >}}) only work if you know that a public key
*really* belongs to who it says. A key without a verified identity is useless: a man-in-the-middle
gives you theirs and you happily encrypt for them. **PKI (Public Key Infrastructure)** solves this:
it binds keys to identities through **certificates** signed by trusted authorities.

## The certificate: a signed identity

An **X.509** certificate is essentially a signed statement: "this public key belongs
to this subject", with the signature of whoever attests it.

```text {hl_lines=[2,3,6]}
Certificate (simplified):
  subject:        www.esempio.it         ← who it belongs to
  public key:     30 82 01 0a...         ← the key bound to the identity
  validity:       from ... to ...
  issuer:         Intermediate CA X
  SIGNATURE of the issuer                 ← the CA vouches for the binding
```

The certificate is not secret: it is public. Its strength lies in the issuer's *signature*, which you can
verify, provided you trust the issuer. And here the chain begins.

## The chain of trust

No single authority directly signs every certificate in the world. Trust is hierarchical:

```mermaid
flowchart TD
    ROOT[Root CA<br/>self-signed, in the trust store<br/>of your OS/browser] -->|signs| INT[Intermediate CA]
    INT -->|signs| LEAF[Site certificate<br/>www.esempio.it]
    LEAF -.verify going up.-> INT
    INT -.up to a root<br/>I already trust.-> ROOT
    style ROOT fill:#fde2e4,stroke:#e63946
```

Your operating system and browser contain a **trust store**: a set of a few hundred
*root CAs* you trust up front. When you visit a site, the browser receives the leaf certificate and the
chain of intermediates, and verifies each signature going up to a trusted root. If the chain holds and
everything is valid (correct name, not expired, not revoked), the connection is authenticated. This is what
happens at every [TLS]({{< relref "post/tls-deep-dive" >}}) handshake.

## The weak point: revocation

What happens if a private key is compromised *before* the certificate expires? It must be
**revoked**. But revocation has historically been the Achilles heel of PKI:

```text {hl_lines=[2,3]}
CRL (revocation lists) → large, rarely downloaded: slow to update
OCSP (online query)    → one request per certificate: slow, and a privacy problem
OCSP stapling          → the server attaches proof of non-revocation: better, but not widespread
modern trend           → SHORT-LIVED certificates (e.g. 90 days, Let's Encrypt) + automation
```

OCSP is in retreat: Let's Encrypt switched off its servers on 6 August 2025 and only publishes CRLs. Meanwhile the CA/Browser
Forum rules are shortening the maximum certificate lifetime for everyone: 200 days from March 2026, 100 from March 2027,
47 from March 2029.

The winning direction is to shrink the problem at the source: **short-lived** certificates, renewed
automatically. If a certificate lasts 90 days, a compromise has a short window even
without timely revocation: the same principle as ephemeral credentials seen for
[secrets]({{< relref "post/gestione-dei-segreti" >}}) and forward secrecy.

## The systemic risk: a compromised CA

The whole of PKI rests on trust in CAs. A compromised or dishonest CA can issue a valid certificate
for *any* domain, enabling a man-in-the-middle the browser would accept. It is a
real risk, and it has already happened. The defence is [Certificate Transparency]({{< relref "post/certificate-transparency" >}}):
every issued certificate ends up in public append-only logs, so a fraudulent issuance for your
domain is *visible* and detectable, even though technically valid. Transparency does not prevent abuse,
but it makes it impossible to hide, and that changes the incentives.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> the whole system rests on trusting a few hundred CAs I do not know, put into my browser by someone else. Isn't that a fragile, centralised trust model?</summary>
<p>Yes, it is fragile and partly centralised, and the security community openly acknowledges it. But it is
also the best practical compromise found so far for a problem that, on a planetary scale, has no
perfect solutions, and over time it has been reinforced exactly at the points you mention. Start with the underlying
problem: billions of people must be able to verify the identity of millions of sites they have never
contacted, without a prior meeting. Any solution needs a shared <em>starting point of
trust</em>, because trust is not created out of nothing. The theoretical alternatives all have worse flaws
at scale: manual fingerprint verification (like SSH on first login) does not scale to a web where
you visit hundreds of new domains; PGP's web of trust, where you trust whoever your
contacts trust, is elegant but too complex for the average user and unevenly covered. Hierarchical
PKI won because it delegates the verification work to specialised entities and spreads its cost over everyone.
Now, the flaws you raise are real and have been attacked on several fronts. First, "I don't know those
CAs": true, but you are not the one who has to trust them blindly. The trust store maintainers (the makers of operating
systems and browsers) run strict root programs, with audits, technical requirements and the power to
<em>expel</em> a CA that misbehaves, which has happened to major CAs that issued improper
certificates. Trust is not eternal, it is conditional and revocable. Second, "a CA can issue for
any domain": this was the most serious hole, and it is exactly what Certificate Transparency has
closed by making every issuance <em>public and verifiable</em>: a fraudulent certificate for your
bank can no longer be issued in secret, it would show up in monitored logs. In addition, mechanisms
such as CAA records let a domain declare <em>which</em> CAs may issue for it,
narrowing the surface. Third, centralisation: it is mitigated by the fact that roots are many and
independent, and one's mistakes do not compromise the others. It remains true that an attacker with state
resources, able to bend or compromise a trusted CA, is a serious threat against which PKI alone is
not enough, which is why for very high sensitivity cases you add layers such as
certificate pinning. The honest picture: PKI is an imperfect, centralised trust model, but one that is
<em>watched, revocable and made transparent</em>, and it works at a scale where "purer"
models fail. It is not trusting blindly: it is trusting a system with controllers, consequences and, now,
public witnesses.</p>
</details>
{{< /rawhtml >}}

## Conclusion

PKI binds keys to identities through certificates signed in a chain that goes back to a few trusted roots;
revocation is the weak point, mitigated by short-lived certificates, and the risk of a compromised CA
is made visible by Certificate Transparency. With this the building blocks of applied cryptography are
complete: encryption, integrity, authenticity, key exchange, signatures and trust. But all of this
rests on mathematical problems that a quantum computer could one day solve. What changes, and
what to do today, is the last chapter.
