---
title: "MTA-STS and TLS-RPT: making TLS mandatory between mail servers"
description: "SMTP only encrypts opportunistically, and anyone on-path can strip STARTTLS without anybody noticing. MTA-STS publishes a policy that makes TLS mandatory, TLS-RPT tells you when something is wrong: how they work, how to configure them and how to test them."
slug: "mta-sts-tls-rpt"
date: 2026-10-27T09:00:00+02:00
lastmod: 2026-10-27T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - TLS
    - DNS Security
    - Attacks
    - Hardening
keywords:
    - MTA-STS
    - TLS-RPT
    - STARTTLS
    - SMTP
    - downgrade attack
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 8461 — SMTP MTA Strict Transport Security (MTA-STS)"
    description: "The specification of the MTA-STS policy, the DNS record and the testing/enforce modes."
    website: https://www.rfc-editor.org/rfc/rfc8461
  - title: "RFC 8460 — SMTP TLS Reporting"
    description: "The format of the JSON reports and the _smtp._tls record to receive them."
    website: https://www.rfc-editor.org/rfc/rfc8460
  - title: "RFC 3207 — SMTP Service Extension for Secure SMTP over TLS"
    description: "The original STARTTLS command, at the root of the downgrade problem."
    website: https://www.rfc-editor.org/rfc/rfc3207
---

## Why it matters

When one mail server delivers a message to another, the SMTP session starts in cleartext on port 25 and
only switches to TLS after the `STARTTLS` command (RFC 3207). The client doesn't know *in advance* whether the
recipient supports it, so if negotiation fails it does the "kindest" thing: it delivers in cleartext. This is
**opportunistic** encryption, and an on-path attacker only needs to delete the `250-STARTTLS` line from the
server's reply to get a session they can read and modify. No error, no log on the sender.

[DANE]({{< relref "post/dane-tlsa-dnssec" >}}) solves the problem but requires DNSSEC. **MTA-STS** (RFC 8461)
gets you the same result by relying on the familiar WebPKI model: the recipient publishes over HTTPS a
policy saying "my MXs support TLS with a valid certificate, if you can't use it, don't deliver".
**TLS-RPT** (RFC 8460) completes the picture with daily reports on failures.

## How it works

The domain `example.com` publishes two things: a TXT record that announces the policy exists, and a file
served over HTTPS by a dedicated host, `mta-sts.example.com`.

```mermaid
sequenceDiagram
    participant S as Sending MTA
    participant D as DNS
    participant W as mta-sts.example.com (HTTPS)
    participant M as mx1.example.com
    S->>D: TXT _mta-sts.example.com
    D-->>S: "v=STSv1#59; id=20261027T0900"
    S->>W: GET /.well-known/mta-sts.txt
    W-->>S: mode: enforce, mx, max_age
    Note over S: policy cached for max_age seconds
    S->>M: EHLO + STARTTLS
    M-->>S: certificate for mx1.example.com
    Note over S: MX name in policy and certificate valid?<br/>if not: don't deliver, retry later
    S->>M: DATA (encrypted)
```

The `id` field in the TXT only signals that the policy has changed: the sender downloads it again when
the `id` differs from the cached one. The policy file is plain text:

```text
version: STSv1
mode: enforce
mx: mx1.example.com
mx: mx2.example.com
max_age: 604800
```

`max_age` is in seconds: $604800 = 7 \times 86400$, that is seven days. This number is the real security
parameter. An attacker who blocks or forges the TXT *after* the sender has already cached the policy gets
nothing for $T_{cache} = max\_age$ seconds; but the **first** contact is still unprotected (the TOFU model,
Trust On First Use), as the RFC admits. The higher `max_age`, the longer the protection lasts after each
successful fetch, but the slower the rollback if you get the configuration wrong.

## The attack

You can demonstrate the downgrade in a lab with a MITM that filters the STARTTLS announcement. With `nftables` and a
transparent proxy, or more simply with a `scapy`/`mitmproxy` script that rewrites the `EHLO`
reply, the client sees this:

```bash
# real server
$ nc mx1.example.com 25
220 mx1.example.com ESMTP
EHLO test.local
250-mx1.example.com
250-PIPELINING
250-STARTTLS
250 8BITMIME

# after the MITM: STARTTLS is gone, the sender carries on in cleartext
250-mx1.example.com
250-PIPELINING
250 8BITMIME
```

A second variant is the fake MX: the attacker poisons the DNS answer for `MX example.com` and points it to a
server presenting any certificate at all, because opportunistic SMTP clients normally **do not validate**
the certificate (it is often self-signed even on legitimate servers). Both scenarios are invisible without
an explicit policy.

## The defence

On the DNS side you publish two records (the second enables TLS-RPT):

```text
_mta-sts.example.com.   IN TXT "v=STSv1; id=20261027T0900"
_smtp._tls.example.com. IN TXT "v=TLSRPTv1; rua=mailto:tlsrpt@example.com"
```

The host `mta-sts.example.com` must have a valid WebPKI certificate and serve the file exactly at
`/.well-known/mta-sts.txt`. With nginx:

```nginx {hl_lines=[3,6,9]}
server {
    listen 443 ssl;
    server_name mta-sts.example.com;
    ssl_certificate     /etc/letsencrypt/live/mta-sts.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/mta-sts.example.com/privkey.pem;
    root /var/www/mta-sts;

    location = /.well-known/mta-sts.txt {
        default_type text/plain;
    }
}
```

The recommended path is gradual: start with `mode: testing` (senders deliver anyway but send
TLS-RPT reports about problems), watch the reports for a few weeks, then move to `mode: enforce` and raise
`max_age` to weeks. Every time you change the policy you must **change the `id`** in the TXT, otherwise
senders keep using their cached copy.

On the receiving side it's enough for your MXs to have a valid certificate whose name matches an
`mx:` entry (wildcards such as `*.example.com` are allowed). On the sending side, Postfix doesn't implement
MTA-STS natively: you use the [postfix-mta-sts-resolver](https://github.com/Snawoot/postfix-mta-sts-resolver)
daemon as `smtp_tls_policy_maps`, which translates the policy into a `secure`/`encrypt` rule for each domain.

The TLS-RPT report arrives as compressed JSON: it counts successful and failed sessions, with the reason
(`certificate-expired`, `starttls-not-supported`, `sts-policy-invalid`…). A spike of
`starttls-not-supported` from a single sender is exactly the signature of a downgrade in progress.

## Lab

Goal: check that a test domain enforces the policy. With containerlab, create a Postfix sender,
an MX and a MITM node in between.

1. Publish a `mode: testing` policy and the `_mta-sts` TXT on a test domain.
2. From the MITM, filter `250-STARTTLS` and send an email: it gets delivered, but what do you find in the TLS-RPT reports?
3. Switch to `mode: enforce`, change the `id` and repeat. What changes and why?

{{< rawhtml >}}
<details><summary>Solution</summary>
<p>In <code>testing</code> the sender delivers in cleartext anyway (the policy is only observed), but in the next
report you find a <code>starttls-not-supported</code> entry against your MX: it is the sign that someone,
or something, removed the announcement. After switching to <code>enforce</code> and changing the <code>id</code>, the sender
downloads the policy again; now, seeing no STARTTLS, it refuses to deliver and queues the message with a temporary
error, retrying until the queue timeout. If the cause was a MITM, the message is never
delivered in cleartext; if it was a misconfigured MX of yours, you have just delayed your mail: that's why
you always watch in <code>testing</code> first.</p>
</details>
{{< /rawhtml >}}

## Conclusion

MTA-STS isn't perfect: the first contact stays vulnerable and it depends on the WebPKI. But it costs one DNS record,
a static file and a certificate, and it turns a silent downgrade into a visible error. Always pair it
with TLS-RPT, start in `testing`, change the `id` on every edit, and consider DANE if you already have DNSSEC.

**Related articles:** [DANE and TLSA]({{< relref "post/dane-tlsa-dnssec" >}}) ·
[SPF, DKIM and DMARC]({{< relref "post/email-authentication-spf-dkim-dmarc" >}}) ·
[TLS in depth]({{< relref "post/tls-deep-dive" >}})
