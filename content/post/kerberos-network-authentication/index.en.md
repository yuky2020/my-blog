---
title: "Kerberos: network authentication without ever sending the password"
description: "How Kerberos works (AS-REQ/TGT, TGS-REQ/TGT, Service Ticket), why pre-authentication and AES encryption matter more than the password, and how to configure an MIT KDC with secure policies and monitoring of anomalous tickets."
slug: "kerberos-network-authentication"
date: 2026-11-30T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Hardening
    - Attacks
    - Linux
keywords:
    - Kerberos
    - KDC
    - TGT
    - Service Ticket
    - pre-autenticazione
    - kerberoasting
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 4120 — The Kerberos Network Authentication Service (V5)"
    description: "Complete protocol specification, AS/TGS/AP exchanges and message formats."
    website: https://www.rfc-editor.org/rfc/rfc4120
  - title: "RFC 3961 — Encryption and Checksum Specifications for Kerberos 5"
    description: "Generic cryptographic framework and allowed encryption types (including the dropping of DES/RC4)."
    website: https://www.rfc-editor.org/rfc/rfc3961
  - title: "RFC 6113 — A Generalized Framework for Kerberos Pre-Authentication"
    description: "FAST framework for pre-authentication, designed also to protect against offline password attacks."
    website: https://www.rfc-editor.org/rfc/rfc6113
  - title: "MIT Kerberos Documentation — Encryption types"
    description: "List of supported encryption types and notes on their strength."
    website: https://web.mit.edu/kerberos/krb5-latest/doc/admin/enctypes.html
---

On a corporate network the password should never cross the wire. **Kerberos** (RFC 4120) has been solving this problem since 1988: it authenticates users and services by exchanging encrypted *tickets*, not cleartext secrets, and does so with a single login per session (single sign-on). It is the protocol under Active Directory and under many Unix environments with MIT Kerberos or Heimdal. It completes the AAA picture already seen with [TACACS+ and RADIUS]({{< relref "post/tacacs-radius-aaa-network-devices" >}}): there, administrators authenticate to devices; here, users and services authenticate to each other, on a network assumed to be hostile.

## Why it matters

The underlying idea is **transitive trust in a third party**: client and service never exchange a secret directly, but both trust the **KDC** (Key Distribution Center), which knows everyone's keys. The client proves its identity to the KDC once, gets a *Ticket Granting Ticket* (TGT) and uses it to request tickets for every later service, without retyping the password.

The security of the system rests on one precise assumption: every principal (user or service) shares with the KDC a long-term key $K$, derived from the password: with AES through a slow function (PBKDF2), with the old RC4 through a plain fast hash. If $K$ is weak (short password, obsolete cipher) the whole castle falls, because every ticket is ultimately encrypted in a chain starting from that key.

## How it works

```mermaid
sequenceDiagram
    participant C as Client
    participant AS as KDC (Authentication Server)
    participant TGS as KDC (Ticket Granting Server)
    participant S as Service

    C->>AS: AS-REQ (principal, timestamp encrypted with K_client)
    AS->>C: AS-REP (TGT encrypted with K_tgs, session key encrypted with K_client)
    Note over C: the client decrypts only the session key, not the TGT

    C->>TGS: TGS-REQ (TGT + Authenticator, service name)
    TGS->>C: TGS-REP (Service Ticket encrypted with K_service, new session key)

    C->>S: AP-REQ (Service Ticket + Authenticator)
    S->>C: AP-REP (optional, mutual authentication)
    Note over C,S: from here on they communicate with the ticket's session key
```

Three exchanges, three roles:

1. **AS-REQ / AS-REP**: the client proves it knows $K_\text{client}$ by encrypting a timestamp (*pre-authentication*, RFC 4120). The KDC replies with the **TGT**, encrypted with the key of the `krbtgt` service that only the KDC knows. The client can neither read nor modify it.
2. **TGS-REQ / TGS-REP**: the client presents the TGT to request a ticket for a specific service. No need to retype the password: the TGT already proves who it is.
3. **AP-REQ / AP-REP**: the client presents the *Service Ticket* to the service, which decrypts it with its own key and checks the *Authenticator* (timestamp encrypted with the session key) to rule out a replay.

The Authenticator is protected by a very tight time window: if $\Delta$ is the maximum tolerated clock skew (typically $\Delta = 5\,\text{min}$ in Active Directory), a ticket with a timestamp outside $[t - \Delta,\, t + \Delta]$ is rejected. That is why a KDC and its clients **must** have clocks synchronised via NTP: without it, the whole anti-replay defence stops working.

## The attack

The historic weak point is not the protocol but **what gets encrypted with what**. A Service Ticket for a service account is encrypted with the key derived from that account's password: anyone who can request it (any authenticated user, by design) can take it away and try an offline attack on the password, without touching the KDC a second time. This technique is known as *kerberoasting*:

```text
# any user, already authenticated in the domain, requests
# a Service Ticket for an account with a registered SPN
TGS-REQ  sname = HTTP/app01.example.local
# the KDC replies with a Service Ticket encrypted with
# the service account key: the user saves it
# and tries candidate passwords offline against that blob,
# without generating any further exchange with the KDC
```

The outcome depends entirely on how strong $K$ is. With RC4-HMAC (enctype 23, now deprecated) the key is a plain NT hash of the password: no salt, very fast verification. With AES256-CTS-HMAC-SHA1-96 (enctype 18) the key is derived from PBKDF2 with a salt tied to the principal name: the verification cost per candidate goes up by orders of magnitude, and the salt makes a rainbow table shared between accounts useless.

A second, symmetrical vector is *AS-REP roasting*: if an account has pre-authentication disabled, the attacker gets the AS-REP (encrypted with the key of the **user**, not of the service) without even knowing a valid password, while pre-authentication exists precisely to prevent this case.

## The defence

The defences act on the same point: make $K$ too expensive to brute force offline, and restrict who can even request it.

```ini {hl_lines=[4,6]}
# /etc/krb5kdc/kdc.conf - realm profile
[realms]
    EXAMPLE.LOCAL = {
        supported_enctypes = aes256-cts-hmac-sha1-96:normal
        # require pre-authentication for every new principal
        default_principal_flags = +preauth
        max_renewable_life = 7d 0h 0m 0s
        max_life = 10h 0m 0s
    }
```

```ini {hl_lines=[3]}
# service accounts: no SPNs on privileged users,
# and the password handled as a long, rotated secret, not typed
# kadmin.local -q "ank -e aes256-cts-hmac-sha1-96:normal -randkey svc-http"
# ktutil to export the keytab, not the cleartext password
```

Four complementary layers:

- **Encryption**: disable RC4 and DES at realm level (`supported_enctypes`, which applies to **new** keys: existing ones change only at the next password change), so every stolen Service Ticket requires brute forcing AES with PBKDF2, not a bare NT hash.
- **Mandatory pre-authentication**: removes AS-REP roasting by default for every new account.
- **Service accounts as managed secrets**: long random passwords (generated with `-randkey`), never chosen by a person, rotated periodically through a vault or a Managed Service Account.
- **Monitoring**: a KDC worthy of the name logs every TGS-REQ with its `sname`. A single account requesting tickets for dozens of different SPNs in a few minutes, or massive repeats of AS-REQs failing pre-authentication, are signals to send to the SIEM, see [SIEM and log correlation]({{< relref "post/siem-log-correlation" >}}).

## Lab

In a containerlab lab with an MIT KDC (`krb5-kdc`, `krb5-admin-server`) and two clients, create one principal with enctype `rc4-hmac` and a second with `aes256-cts-hmac-sha1-96`. Use `kvno` to fetch the Service Ticket of both from the client and compare the size of the encrypted blob (`klist -e`). Then answer: why does the *encryption type* visible in the ticket (not the password) already tell you which of the two accounts is more exposed to an offline attack, without even trying to brute force it?

{{< rawhtml >}}
<details><summary>Solution</summary>

With `klist -e` the `Ticket Server` field shows the enctype negotiated for that Service Ticket, because it is encrypted with the account's long-term key, not with a session key negotiated ad hoc. A ticket with `rc4-hmac` means that account's key is (unless `supported_enctypes` has been forced) the unsalted NT hash of the password: verifying a candidate offline costs a single MD4+RC4, thousands of times faster than PBKDF2.

A ticket with `aes256-cts-hmac-sha1-96` instead means the key is derived from PBKDF2 with fixed iterations and salt = realm name + principal: the same work as the KDC, but the cost of each offline cracking attempt goes up by orders of magnitude, and the principal-specific salt prevents reusing a precomputed dictionary across different accounts. The difference is not in the strength of the chosen password but in the enctype allowed by the realm: it is a configuration property, checkable *before* anyone steals a ticket.

</details>
{{< /rawhtml >}}

## Conclusion

Kerberos moves the network authentication problem from "don't show the password on the wire" (already solved well since 1988) to "don't let the system's security depend on the weakest password encrypted with the weakest algorithm". Pre-authentication closes AS-REP roasting by default; modern enctypes make kerberoasting expensive even when a ticket is stolen anyway. For authentication of network devices, rather than of users towards services, the use case of [TACACS+ and RADIUS]({{< relref "post/tacacs-radius-aaa-network-devices" >}}) remains.

[Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
