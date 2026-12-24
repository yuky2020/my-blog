---
title: "SPF, DKIM and DMARC: authenticating who sends your email"
description: "An email sender is as easy to forge as the return address on an envelope. SPF says which servers can send for a domain, DKIM signs the message, and DMARC ties both to the address the user sees and decides what to do with impostors."
slug: "email-authentication-spf-dkim-dmarc"
date: 2026-08-29T09:00:00+02:00
lastmod: 2026-08-29T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - DNS Security
    - Attacks
keywords:
    - SPF
    - DKIM
    - DMARC
    - email spoofing
    - anti-phishing
image: "cover-en.jpg"
toc: true
links:
  - title: "RFC 7208 — Sender Policy Framework (SPF)"
    description: "The standard defining which servers are allowed to send mail for a domain."
    website: https://www.rfc-editor.org/rfc/rfc7208
  - title: "RFC 6376 — DomainKeys Identified Mail (DKIM)"
    description: "The standard for cryptographic signing of email messages."
    website: https://www.rfc-editor.org/rfc/rfc6376
  - title: "RFC 7489 — DMARC"
    description: "The standard that aligns SPF and DKIM and defines the policy for forgeries."
    website: https://www.rfc-editor.org/rfc/rfc7489
---

## Why it matters

SMTP was designed without any sender authentication: writing `From:
ceo@azienda.it` is as easy as writing a fake return address on the back of an envelope. That is the
foundation of phishing and business email compromise. Three DNS records (SPF, DKIM and DMARC) build
an answer layer by layer: *is this server allowed to send for the domain?*, *is the message intact
and genuinely signed by the domain?* and finally *does the address the user sees match?*. All three
sit on top of DNS, so they tie directly into the [chapter on DNS security]({{< relref "post/dns-security-dnssec-doh" >}}).

## SPF: which servers can send

SPF is a TXT record in the domain's DNS that lists the IP addresses authorised to send mail for that
domain. The receiving server extracts the domain from `MAIL FROM` (the envelope, not the visible
header) and checks whether the connecting IP is on the list.

```text
azienda.it.  IN TXT  "v=spf1 ip4:203.0.113.0/24 include:_spf.google.com -all"
```

- `ip4:...` and `include:...` list the legitimate senders.
- `-all` (hard fail) says: any other IP is **not** authorised, reject it.

The catch with SPF: it authenticates the envelope, not the `From:` address the user reads. It also
breaks with forwarding, because the forwarding server is not on the original domain's list.

## DKIM: signing the message

DKIM adds a **cryptographic signature** to the email. The sending server signs the headers and body
with a private key; the public key lives in DNS. The recipient fetches it and verifies the signature.

```mermaid
flowchart LR
    M["Sender<br/>(private key)"] -->|signs header+body| E[Email + DKIM-Signature header]
    E --> R[Recipient]
    R -->|fetches public key| DNS[(DNS _domainkey record)]
    DNS --> V{Valid signature?}
    V -->|yes| OK[Intact and from domain]
    V -->|no| X[Altered or forged]
    style X fill:#fde2e4,stroke:#e63946
```

A valid signature proves two things: the message **was not altered** in transit, and it was signed
by whoever controls the domain's key. Unlike SPF, DKIM survives forwarding, because the signature
travels with the message.

## DMARC: align and decide

On their own, SPF and DKIM authenticate domains the user never sees (the envelope, the signing
domain). DMARC adds the missing piece: **alignment** with the domain in the visible `From:` header.
An email passes DMARC if it passes SPF **or** DKIM *and* the matching domain is aligned with the
`From:` domain.

```text {hl_lines=[1]}
_dmarc.azienda.it.  IN TXT  "v=DMARC1; p=reject; rua=mailto:dmarc@azienda.it; pct=100"
```

The `p=` tag sets the action for messages that fail:

| Policy | Effect |
|---|---|
| `p=none` | do nothing, monitor only (rollout phase) |
| `p=quarantine` | send to spam |
| `p=reject` | reject outright |

The `rua=` field asks recipients to send back **aggregate reports**: who is sending on your behalf,
and whether they passed. These reports are how you move from `none` to `reject` without blocking
legitimate mail.

## The rollout path

The classic mistake is starting at `p=reject` and discovering you just blocked the company
newsletter or the invoicing tool. The right path:

1. Publish SPF and DKIM for every legitimate sender (including third-party services).
2. Publish DMARC with `p=none` and collect `rua` reports for a few weeks.
3. Use the reports to find and fix any unaligned legitimate senders.
4. Move to `p=quarantine`, then to `p=reject` only once the reports are clean.

## Lab

With a test domain (or a lab mail setup such as Mailu or mailcow):

1. Publish an SPF record and verify it with `dig TXT azienda.it`.
2. Generate a DKIM key pair, publish the public key in DNS, and sign a message.
3. Send to a test service (for instance, an account you control) and inspect the
   `Authentication-Results` headers: they should show `spf=pass` and `dkim=pass`.
4. Add DMARC `p=none` with `rua` and watch the first aggregate reports come in.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if my SPF and DKIM already pass, what does DMARC actually add?</summary>
<p>It adds the check both of them miss: alignment with the address the user <em>sees</em>. SPF
authenticates the envelope domain (<code>MAIL FROM</code>), and DKIM authenticates the signing
domain: neither looks at the <code>From:</code> header shown in the mail client. An attacker can
register their own domain, set up spotless SPF and DKIM for it, and put <code>ceo@azienda.it</code>
in the visible <code>From:</code> header. SPF and DKIM pass, but for <em>their</em> domain, not
azienda.it. DMARC is what requires the authenticated domain to <em>match</em> the visible one, and
gives the legitimate domain the power to say "reject anything pretending to be me without proving
it". Without DMARC, SPF and DKIM protect a name the user never reads.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Three records, three questions in sequence: SPF asks whether the server is authorised, DKIM whether
the message is intact and signed by the domain, and DMARC whether all of that aligns with the
address the user sees, plus what to do when it does not. Together they turn a forgeable `From:` into
a verifiable identity, and form the baseline defence against spoofing and phishing. As with DNSSEC,
the strength is in a data-driven gradual rollout: `p=none`, the reports, then `reject`.
