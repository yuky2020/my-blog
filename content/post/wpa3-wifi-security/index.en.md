---
title: "Wi-Fi security and WPA3: what really changes"
description: "WPA2 held up for years but showed its limits with KRACK and offline handshake cracking. WPA3 brings SAE, forward secrecy and protected management frames. How it works and what migrates."
slug: "wpa3-wifi-security"
date: 2026-10-01T09:00:00+02:00
lastmod: 2026-10-01T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Wireless
    - Hardening
keywords:
    - WPA3
    - SAE
    - sicurezza Wi-Fi
    - KRACK
    - 802.11
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "Wi-Fi Alliance — WPA3 Specification"
    description: "The official WPA3 specification from the Wi-Fi Alliance."
    website: https://www.wi-fi.org/discover-wi-fi/security
  - title: "RFC 7664 — Dragonfly Key Exchange (SAE)"
    description: "The key exchange WPA3-Personal is based on."
    website: https://www.rfc-editor.org/rfc/rfc7664
---

## Why it matters

Wi-Fi is the only transmission medium that anyone can listen to from the car park without plugging in
a cable. For twenty years the protection was WPA2, solid but with two weaknesses that became famous:
the **KRACK** attack of 2017 and, above all, the ability to capture the handshake and try passwords
**offline**, with no speed limit. WPA3, mandatory in Wi-Fi 6 certified devices, changes exactly
these rules.

## The WPA2 problem: a capturable handshake

In WPA2-Personal the session key is derived from the shared password through a 4-way handshake.
An attacker doesn't need the password to capture the handshake: they just need to listen to a client
connecting (or force it to reconnect with a deauthentication frame). Then, offline, they try billions
of passwords per second against that capture.

```mermaid
flowchart LR
    A["Attacker<br/>listening"] -->|deauth| C[Client]
    C -->|reconnects| AP[Access Point]
    A -.captures the 4-way handshake.-> H[(Handshake)]
    H --> Crack["Offline cracking<br/>billions of attempts/s"]
    style A fill:#fde2e4,stroke:#e63946
```

The time to break a password depends only on its entropy. With an alphabet of size $N$ and length $L$,
the space to search is:

$$
S = N^{L}
$$

A password of 8 lowercase characters ($N=26$, $L=8$) has about $2 \times 10^{11}$ combinations:
a few hours on modern hardware. That's why in WPA2 security depends entirely on the strength of the
password.

## What changes with WPA3: SAE

WPA3-Personal replaces the handshake with **SAE (Simultaneous Authentication of Equals)**, based on
the Dragonfly exchange. The key difference: SAE is a **PAKE** (Password-Authenticated Key
Exchange). The password is no longer used in a way that lets you verify it offline against a passive
capture.

Practical consequences:

- **No offline cracking**: capturing the SAE exchange gives the attacker nothing to attack offline.
  Every attempt requires a **new interaction** with the access point, which can be limited (rate
  limiting) and detected.
- **Forward secrecy**: every session uses a fresh key. Stealing the password tomorrow doesn't
  decrypt the traffic captured today.
- **Protection even with weak passwords**: not an invitation to use them, but a mediocre password no
  longer falls in a few hours as it did with WPA2.

## Protected Management Frames

WPA3 makes **Protected Management Frames (PMF, 802.11w)** mandatory. Management frames, including
deauthentication, are now authenticated. The deauth attack that forced reconnection (the first step
of the diagram above) no longer works: the access point ignores forged deauth frames.

## The configuration (hostapd)

On a Linux access point with `hostapd`:

```text {hl_lines=[2,3,5]}
# WPA3-Personal
wpa=2
wpa_key_mgmt=SAE                 # SAE instead of WPA-PSK
ieee80211w=2                     # PMF mandatory
sae_require_mfp=1                # SAE requires protected management frames
rsn_pairwise=CCMP
```

The highlighted lines enable SAE (`wpa_key_mgmt=SAE`) and make PMF mandatory (`ieee80211w=2`), the two
pillars of WPA3.

### Transition mode

Many old devices don't speak WPA3. **Transition mode** (`wpa_key_mgmt=WPA-PSK SAE`) lets WPA2 and
WPA3 clients coexist. But beware: in this mode an attacker can attempt a **downgrade**, forcing the
client to use WPA2 and reopening offline cracking. Transition mode is a compromise for compatibility,
not a fully secure configuration: where possible, pure SAE.

## Lab

With a Wi-Fi card that supports AP mode and `hostapd`:

1. Configure one AP with WPA2-PSK and one with WPA3-SAE.
2. With WPA2, capture a handshake (`airodump-ng`) and note that it can be attacked offline.
3. With WPA3-SAE, verify that the same approach produces no material that can be attacked offline.
4. Try a deauth frame with PMF on: the AP must ignore it.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if WPA3 protects even weak passwords, do you still need a long one?</summary>
<p>Yes. SAE removes <em>offline</em> cracking, but not the <em>online</em> attack: an attacker can still
try passwords against the access point, one attempt at a time, by interacting with it. It's much slower
and detectable (and can be limited with rate limiting), but a trivial password like "password1" would
still fall to an online dictionary attack. WPA3 raises the cost of the attack enormously, it doesn't
bring it to zero: a long, random password is still the foundation. The difference is that with WPA2
even a decent password fell offline, with WPA3 only the really weak ones fall, and only online.</p>
</details>
{{< /rawhtml >}}

## Conclusion

WPA3 isn't a touch-up of WPA2: it changes the attack model. SAE removes offline cracking of
handshakes, forward secrecy protects past traffic, PMF closes deauth attacks. The remaining weak
point is transition mode, where downgrading to WPA2 reopens the old problems. Where devices allow it,
pure SAE; and, as always, a strong password.
