---
title: "Phishing-resistant MFA: FIDO2 and WebAuthn"
description: "Not all MFA is equal. OTPs and push prompts get stolen with phishing and MFA fatigue. FIDO2/WebAuthn binds the credential to the domain and makes it non-transferable: how passkeys work and why they stop phishing."
slug: "mfa-resistente-al-phishing"
date: 2026-06-09T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Identity
    - Attacks
keywords:
    - MFA
    - FIDO2
    - WebAuthn
    - passkey
    - phishing resistant
image: "cover-en.jpg"
toc: true
links:
  - title: "FIDO Alliance — FIDO2"
    description: "The FIDO2 standard for phishing-resistant authentication."
    website: https://fidoalliance.org/fido2/
  - title: "W3C — Web Authentication (WebAuthn)"
    description: "The browser API that implements FIDO2 with cryptographic keys."
    website: https://www.w3.org/TR/webauthn-2/
---

## Why it matters

If [identity is the perimeter]({{< relref "post/identita-il-nuovo-perimetro" >}}), authentication is
the lock. And not all locks are equal: adding "a second factor" isn't enough if that factor can be
stolen by trickery. Much of today's breaches don't break cryptography, they steal credentials,
including MFA codes, with phishing. **Phishing-resistant** MFA (FIDO2/WebAuthn) closes exactly this
road, and it is the kind of authentication Zero Trust requires.

## Why OTPs and push prompts aren't enough

The most widespread factors can be stolen because the user can be tricked into handing them over:

- **OTP (time-based codes)**: a phishing site imitating the real one asks for the code; the user types
  it; the attacker forwards it to the real site in real time. The code doesn't know *who* you are
  giving it to.
- **"Approve/deny" push**: the attacker attempts the login and the user gets the request; with
  **MFA fatigue** (repeated requests, at night) sooner or later someone approves out of exhaustion.
- **SMS**: on top of that it suffers from SIM swapping.

The common flaw: the factor is not **bound to the legitimate site**. The user is the link that can be
steered to the wrong place.

## The FIDO2 idea: bind the credential to the domain

FIDO2/WebAuthn uses **public key cryptography** and binds the credential to the **origin** (the domain)
it was created for. The private key lives in an authenticator (security key, TPM, the phone's Secure
Enclave) and is **never given to the site**, which only receives a signature. (Synced passkeys do move
from one device to another, but encrypted by the password manager.)

```mermaid
sequenceDiagram
    participant U as User + authenticator
    participant B as Browser
    participant S as Site (origin)
    S->>B: challenge + expected origin
    B->>U: sign challenge (binds to the browser's real origin)
    Note over U: private key never leaves
    U->>B: signature
    B->>S: signature verified with public key
```

The decisive point: the browser includes the **real origin** in the signature. If the user is on a
phishing site (`banca-login.evil.com`), the browser doesn't even offer the `banca.it` credential, and a
signature made for another domain would be rejected by the real site anyway. The credential is **not
transferable** to a different domain. Phishing stops working not because the user is more careful, but
because the technique is ineffective.

## Passkeys: usable FIDO2

**Passkeys** are FIDO2 credentials that are either syncable (via the operating system's keychain) or
bound to a device. They make FIDO2 practical for the general public: no password, unlock with biometrics
or a local PIN, and phishing resistance out of the box. For Zero Trust they are the preferred factor for
users; for high-privilege accounts, dedicated hardware security keys.

## Registration and verification, briefly

```text {hl_lines=[2,6]}
# registration (once)
navigator.credentials.create(...)   # generates a key pair bound to this origin
# → the public key is stored by the site, the private one stays in the authenticator

# login (every time)
navigator.credentials.get(...)      # signs the challenge ONLY for this origin
# → the server verifies the signature with the registered public key
```

The two highlighted lines are the heart of it: creation binds the credential to the origin, and login
signs only for that origin. No shared secret ever travels.

## Don't forget recovery

The weak link of any strong MFA is **account recovery**: if "I lost my key" falls back to a code by
email or a secret question, the attacker aims there. Recovery has to be treated with the same rigour: a
second authenticator registered in advance, or a verified process, not an SMS backdoor.

## Lab

With a WebAuthn library in the lab (or an IdP like Keycloak that supports FIDO2) and a security key or a
passkey:

1. Register a FIDO2 credential on a test app served from `localhost`.
2. Log in with the passkey/key: no password.
3. Simulate phishing: serve the same app from a different host and check that the authenticator does
   **not** produce a valid signature for the wrong origin.
4. Register a second authenticator as recovery and try losing the first one.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if the passkey is on my phone and I lose the phone, am I not locked out of everything?</summary>
<p>That is the right worry, and the reason modern passkeys are designed around recovery, not just access.
Two mechanisms solve it. First: synced passkeys live in your ecosystem's keychain (Apple, Google, a
password manager) and are restored on the new device once you have authenticated to that account: the
passkey is not a prisoner of a single piece of hardware. Second, and always recommended at work: register
<em>at least two</em> authenticators in advance (for example the phone plus a hardware key kept somewhere
safe), so losing one doesn't lock you out. The real risk isn't losing access, it is <em>weak</em>
recovery: if "I lost everything" falls back to a code by email, you have reopened exactly the door FIDO2
had closed. Recovery has to be designed as strong as access.</p>
</details>
{{< /rawhtml >}}

## Conclusion

MFA only counts if it is phishing-resistant: OTPs and push prompts get stolen because they don't know who
they are being handed to; FIDO2/WebAuthn doesn't, because it binds the credential to the domain and never
hands the key to any site. It is the factor Zero Trust requires for users and, all the more, for
administrators. Once the identity is authenticated, you need the engine that decides what it can do: PDP
and PEP, the next chapter.
