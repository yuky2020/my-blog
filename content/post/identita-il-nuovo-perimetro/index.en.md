---
title: "Identity is the new perimeter"
description: "If the network no longer confers trust, something has to: identity. In Zero Trust every access starts from who you are, user or service, verified on every request. IAM, SSO, federation and why identity is the control plane."
slug: "identita-il-nuovo-perimetro"
date: 2026-06-02T09:00:00+02:00
lastmod: 2026-06-02T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Network Security
    - Identity
keywords:
    - identità
    - IAM
    - SSO
    - federazione delle identità
    - piano di controllo
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenID Connect"
    description: The identity layer on top of OAuth 2.0, the basis of modern SSO.
    website: https://openid.net/developers/how-connect-works/
  - title: "NIST SP 800-63 — Digital Identity Guidelines"
    description: The guidelines on identity and authentication assurance levels.
    website: https://pages.nist.gov/800-63-3/
---

## Why it matters

In the previous chapter we took away the network's power to confer trust
([beyond the perimeter]({{< relref "post/oltre-il-perimetro" >}})). But trust has to rest on something: in
Zero Trust that something is **identity**. No longer "which IP you come from", but "who you are and what
you're allowed to do". Identity becomes the **control plane**: the point every access decision starts from.
If identity is weak, the rest of the architecture stands on sand.

## Identity: not just users

A common mistake is to think of identity as only the human user. In Zero Trust these also have a verifiable
identity:

- **Devices**: the laptop, the phone (ch. 09).
- **Workloads**: services, containers, functions, which authenticate each other with
  [mTLS]({{< relref "post/identita-dei-workload-mtls" >}}) and identities such as
  [SPIFFE]({{< relref "post/spiffe-e-spire" >}}).
- **External services**: third-party APIs, partners.

Every actor that makes a request has an identity, and every identity is verified.

## The identity control plane

```mermaid
flowchart TD
    subgraph CP["Control plane: Identity Provider (IdP)"]
        DIR[(Directory<br/>users/groups)]
        AUTH[Authentication + MFA]
        TOK[Token issuance]
    end
    U[User / service] -->|authenticates| AUTH
    AUTH --> TOK
    TOK -->|signed token| APP1[App A]
    TOK -->|signed token| APP2[App B]
    DIR --> AUTH
    style CP fill:#fde2e4,stroke:#e63946
```

A central **Identity Provider (IdP)** authenticates the identity once and issues **signed tokens** (OpenID
Connect / SAML) that applications verify. Centralising authentication means one place to enforce MFA, one
place to revoke access, one register of who is who.

## SSO and federation

**Single Sign-On (SSO)** lets an identity access many applications with a single strong authentication at
the IdP. **Federation** extends this across organisations and domains: a partner authenticates with its own
IdP, and ours trusts that assertion through an established trust relationship.

The benefit for Zero Trust is twofold: fewer passwords around (less to steal) and a single point to apply
policies. The downside to manage: the IdP becomes the number one target, and if it falls, everything falls.
That's why chapter 04 pays attention to phishing-resistant authentication.

## A token is not an eternal pass

An OIDC/SAML token says "this identity has been verified". But in Zero Trust having it is not enough: what
matters is **how long** it's valid and **what** it authorises. Short-lived tokens, minimal scopes, and
verification on every access (not "I have the token, I get in everywhere"). The token proves identity;
authorisation remains a separate decision of the
[PDP]({{< relref "post/pdp-pep-il-motore-delle-policy" >}}).

```text {hl_lines=[4,5]}
# essential claims of a token (conceptual)
sub: alice@azienda.it      # who
aud: app-gestionale        # for which service
exp: +10m                  # SHORT expiry
scope: ordini:lettura      # LEAST privilege, not "everything"
```

## Strong identity as a prerequisite

If identity is the perimeter, it must be made robust before everything else:

1. A single **authoritative source** of identities (directory), with no ghost accounts.
2. **MFA** everywhere, ideally phishing-resistant (ch. 04).
3. Immediate **deprovisioning**: when someone leaves, their access disappears at once.
4. Separation between **authentication** (who you are) and **authorisation** (what you can do), so you can
   change privileges without touching identity.

## Lab

With an open source IdP (Keycloak or Authentik) in the lab:

1. Set up an IdP and two test applications that trust it via OpenID Connect.
2. Enable SSO: authenticate once and access both apps without logging in again.
3. Set short-lived tokens and watch the renewal.
4. Revoke the user in the IdP and check that access to both apps drops.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> doesn't centralising everything on the IdP create a catastrophic single point of failure?</summary>
<p>Yes, and it has to be faced openly: the IdP becomes the most critical system in the whole architecture,
both for availability and for security. But the alternative, identities and passwords scattered across
dozens of systems, each with its own logic, isn't any safer, it's just harder to defend and to revoke.
Concentration is an advantage <em>if</em> you treat it as such: high availability and redundancy so you
don't get locked out, phishing-resistant MFA for accounts, strict protection of the IdP administrators, and
monitoring of every anomalous authentication. You move the risk from "many mediocre targets" to "one
critical, well-defended target": it's a better trade-off, but only if you really defend that target.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Once taken away from the network, trust rests on identity: users, devices and workloads, each with an
identity verified on every access through a central IdP. Identity is the control plane of Zero Trust, and
so it must be made strong first. The most fragile part of identity is authentication: in the next chapter we
make it phishing-resistant.
