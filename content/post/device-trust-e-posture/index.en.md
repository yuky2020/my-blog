---
title: "Device trust and posture: the other half of identity"
description: "A legitimate user on a compromised device is still a risk. Zero Trust verifies the device too: hardware identity, encryption, patches, EDR. How posture feeds into the access decision and why it changes everything."
slug: "device-trust-e-posture"
date: 2026-07-14T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Identity
    - Hardening
keywords:
    - device trust
    - device posture
    - TPM
    - attestazione
    - compliance endpoint
image: "cover-en.jpg"
toc: true
links:
  - title: "TCG - Trusted Platform Module"
    description: "The TPM standard, foundation of hardware identity and device attestation."
    website: https://trustedcomputinggroup.org/resource/trusted-platform-module-tpm-summary/
---

## Why it matters

[Explicit verification]({{< relref "post/zero-trust-i-cinque-principi" >}}) uses *all* available
signals, and the device is one of the most important. A completely legitimate user, with
[phishing-resistant MFA]({{< relref "post/mfa-resistente-al-phishing" >}}), logging in from a laptop
infected with malware is still a vector: the attacker rides the authenticated user's session. User
identity alone is not enough; you also need the identity and **state** of the device. It is the other
half of the identity perimeter.

## Two questions about the device

Zero Trust asks the device two separate questions:

1. **Identity**: is this a device we know and manage? (Not just any random laptop.)
2. **Posture**: is it in a healthy state? (Encrypted, up to date, running EDR, not jailbroken.)

```mermaid
flowchart LR
    DEV[Device] --> ID{Known identity?}
    ID -->|yes| POS{Healthy posture?}
    ID -->|no| DENY[Deny / guest only]
    POS -->|yes| OK[Full access]
    POS -->|partial| LIM[Reduced access]
    POS -->|no| DENY
    style DENY fill:#fde2e4,stroke:#e63946
```

Posture is not binary: a nearly compliant device can get **reduced** access instead of being rejected
outright. That is the graduality of adaptive access (ch. 15).

## Hardware identity: the TPM

Strong device identity is anchored in hardware. The **TPM (Trusted Platform Module)** is a chip that
stores keys that never leave the device and can **attest** the boot state (secure boot, measurements
of loaded components). A certificate bound to the TPM becomes the device's identity, the machine
equivalent of a [hardware security key]({{< relref "post/mfa-resistente-al-phishing" >}}) for a user:
non-transferable, non-clonable.

This identity is used for network access via [802.1X / EAP-TLS]({{< relref "post/nac-8021x" >}}) and
for ZTNA checks.

## Posture signals

Posture is built from concrete signals collected by a management agent (MDM/EDR):

| Signal | Why it matters |
|---|---|
| Disk encrypted | a stolen device does not expose data |
| OS updated / patched | no known vulnerabilities left open |
| EDR active and healthy | detection running on the device |
| Local firewall active | smaller attack surface |
| No jailbreak/root | the OS security model is intact |

These signals feed into the [PDP]({{< relref "post/pdp-pep-il-motore-delle-policy" >}}): the access
decision combines user identity **and** device posture.

## The unmanaged device

Not every login comes from a corporate device: BYOD and external contractors exist. Zero Trust does
not ban them outright; it treats them for what they are (less trusted) and grants **reduced** access:
web apps only via clientless [ZTNA]({{< relref "post/ztna-oltre-la-vpn" >}}), no data downloads,
shorter sessions. Trust matches what you can actually verify.

```text {hl_lines=[3,4]}
# conceptual policy: access based on device
se dispositivo gestito E cifrato E patchato:  accesso pieno
se dispositivo gestito ma non conforme:        accesso ridotto + remediation
se dispositivo non gestito (BYOD):             solo web, sola lettura, no download
altrimenti:                                     nega
```

## Lab

Using an open-source MDM/compliance tool (or an attestation script) and
[802.1X]({{< relref "post/nac-8021x" >}}):

1. Issue a device certificate bound to the TPM (where available) and use it for network access.
2. Collect basic posture signals (disk encryption, patch status) with a script.
3. Write a policy that grants full access only when all signals are green, and reduced access otherwise.
4. Degrade one signal (turn off encryption on a test VM) and watch access tighten.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> posture signals come from an agent on the device; if the machine is compromised, couldn't the agent lie and report itself healthy?</summary>
<p>That is the most serious criticism of device trust, and the answer is to root trust in hardware, not
software. A software agent on a fully compromised machine <em>can</em> be tampered with: that is why the
strongest signals come not from the agent, but from <strong>hardware attestation</strong>. The TPM
measures the boot chain and signs those measurements with a key malware cannot extract: a system with a
bootkit or secure boot disabled produces an attestation that does not match, and you catch it regardless
of what the agent claims. There is a limit, though: those measurements describe <em>boot</em>. Malware
that lands later, while the system is already running, does not change them. That is why software signals
(patches, EDR) remain necessary, even though they are not the root of trust. The principle is the same as
<a href="/p/mfa-resistente-al-phishing/">FIDO2</a>: the proof originates in a secure element that
compromised software does not control. Where attestation hardware is missing (old devices, BYOD), you
honestly treat the device as less trusted and grant less, instead of pretending you have a guarantee you
do not.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Zero Trust verifies the device as much as the user: hardware-anchored identity (TPM) and posture
(encryption, patches, EDR) feed into an access decision that is gradual rather than binary. The
unmanaged device is not banned; it is limited to what can be verified. Once user and device are
verified, the next step is tightening *what* they can do: least privilege and Just-in-Time access, the
next chapter.
