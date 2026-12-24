---
title: "802.1X and NAC: authenticating whoever plugs into the port"
description: "Port security stops fake MACs, but it doesn't check who you are. 802.1X authenticates every device before giving it network access, with EAP and a RADIUS server. How network access control works."
slug: "nac-8021x"
date: 2026-10-02T09:00:00+02:00
lastmod: 2026-10-02T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Hardening
    - Zero Trust
keywords:
    - 802.1X
    - NAC
    - RADIUS
    - EAP
    - network access control
image: "cover-en.jpg"
toc: true
links:
  - title: "IEEE 802.1X-2020"
    description: "The Port-Based Network Access Control standard."
    website: https://standards.ieee.org/ieee/802.1X/7345/
  - title: "RFC 3748 — Extensible Authentication Protocol (EAP)"
    description: "The EAP framework that 802.1X builds on."
    website: https://www.rfc-editor.org/rfc/rfc3748
  - title: "FreeRADIUS"
    description: "The most widespread open source RADIUS server, used in the lab."
    website: https://www.freeradius.org/
---

## Why it matters

In the [chapter on L2 attacks]({{< relref "post/layer2-attacks-arp-spoofing" >}}) port security
limited how many MACs a port can use. But a MAC can be spoofed in a second: it doesn't prove **who** you are,
only that you use a certain address. In a serious network (an office, a campus) a device
needs to **authenticate** before it gets access to the LAN. That is 802.1X, the heart of Network Access
Control (NAC): the switch port stays closed until you can prove you have the right to
get in.

## The three actors

802.1X defines a three-way conversation:

```mermaid
flowchart LR
    S["Supplicant<br/>(the device)"] <-->|EAPOL| A["Authenticator<br/>(the switch / AP)"]
    A <-->|RADIUS| R["Authentication Server<br/>(RADIUS)"]
    R -.decides.-> A
    A -.opens or closes the port.-> S
```

- **Supplicant**: the client that wants in (a PC, a phone).
- **Authenticator**: the switch or access point. It doesn't decide: it's a go-between. It keeps the port in the
  "unauthorised" state and only forwards authentication traffic (EAPOL) until it gets the green
  light.
- **Authentication Server**: typically **RADIUS**. It is the one that checks the credentials and tells the
  switch yes or no.

The separation is the strength: the switch stores no credentials, they are centralised in the server.
Adding or revoking a user happens in one place.

## EAP: the method inside the protocol

802.1X carries **EAP**, which is not a single method but a container. The method you choose decides
*how* you authenticate:

| EAP method | Credential | Notes |
|---|---|---|
| EAP-TLS | client certificate | the most secure; needs a PKI |
| PEAP / EAP-TTLS | username + password inside a TLS tunnel | easier to roll out |
| EAP-MD5 | password hash | obsolete, no protection: don't use it |

EAP-TLS ties access to a per-device **certificate**: no passwords to steal, and it integrates
with an internal PKI. It is the best choice wherever you can manage certificate issuance.

## The authentication flow

```mermaid
sequenceDiagram
    participant S as Supplicant
    participant A as Authenticator (switch)
    participant R as RADIUS
    Note over A: port in "unauthorised" state
    S->>A: EAPOL-Start
    A->>S: EAP-Request Identity
    S->>A: EAP-Response Identity
    A->>R: RADIUS Access-Request
    R->>S: EAP challenge (via switch)
    S->>R: EAP response (certificate or credentials)
    R->>A: RADIUS Access-Accept (+ assigned VLAN)
    Note over A: port authorised, traffic allowed
```

A powerful detail: in the `Access-Accept` the server can say **which VLAN** to assign to the
port. So an employee lands in the office VLAN, a guest device in the guest one, a
VoIP phone in its own, all decided by identity, not by the physical port. This is dynamic
segmentation, close to the [Zero Trust]({{< relref "post/zero-trust-architecture" >}}) principle.

## Configuration: the switch and RADIUS

On the switch side (Cisco-like syntax):

```text {hl_lines=[2,4]}
! enable 802.1X globally and on the port
dot1x system-auth-control
interface Gi0/1
  authentication port-control auto      ! the port requires authentication
  dot1x pae authenticator
  spanning-tree portfast
```

The `authentication port-control auto` line is the pivot: it puts the port in controlled mode,
where access depends on the outcome of 802.1X.

On the FreeRADIUS side, a client (the switch) in `clients.conf` and the users/certificates in the backend. The
server evaluates the requests and answers Accept/Reject, optionally with the VLAN attributes.

## The problem of devices without a supplicant

Not everything speaks 802.1X: printers, IP cameras, old equipment. There are fallbacks for them:

- **MAB (MAC Authentication Bypass)**: the port authenticates based on the MAC (weak, but at least
  centralised and tracked).
- **Guest VLAN**: whoever doesn't authenticate ends up in an isolated VLAN with minimal access.

MAB inherits the weakness of MAC spoofing: use it only where 802.1X is impossible, and heavily
restrict what that VLAN can reach.

## Lab

With FreeRADIUS and a switch (or `hostapd` in wired 802.1X mode, or Open vSwitch with a
`wpa_supplicant` supplicant):

1. Configure FreeRADIUS with a test user (PEAP) and the switch as a RADIUS client.
2. On the client, configure `wpa_supplicant` for 802.1X and connect.
3. Watch the port go from "unauthorised" to "authorised".
4. Try connecting a device without credentials: it must stay blocked or end up in the guest
   VLAN.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> 802.1X authenticates the port at the start; what stops an attacker from unplugging the authenticated PC's cable and connecting their own?</summary>
<p>This is a real limit of "classic" 802.1X. If the port authenticates once and then stays open, an
attacker who steps in physically after authentication (or with a hub between PC and socket) can
ride the session. The countermeasures are: <strong>periodic re-authentication</strong> (the
server forces new checks at intervals), pairing it with MACsec (802.1AE), which encrypts and authenticates
every frame at layer 2, and monitoring link-down on the port (if the cable is unplugged, the port
goes back to unauthorised). It is also why 802.1X is an access control, not an absolute
guarantee: it has to be paired with segmentation and monitoring.</p>
</details>
{{< /rawhtml >}}

## Conclusion

802.1X moves access control from the physical port to identity: nobody gets onto the network without
authenticating to a central RADIUS server, and the VLAN can be assigned based on who you are. It is
the step port security alone can't take. The open points (devices without a supplicant,
sessions after authentication) are covered with limited MAB, re-authentication and, where needed,
MACsec.
