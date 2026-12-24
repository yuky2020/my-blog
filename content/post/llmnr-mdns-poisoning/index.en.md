---
title: "LLMNR, mDNS and NBT-NS poisoning: when the DNS fallback works for the attacker"
description: "How multicast name resolution protocols work, how a host on the same LAN answers first and collects NetNTLMv2 hashes, and how to disable, filter and detect them."
slug: "llmnr-mdns-poisoning"
date: 2026-11-16T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - Hardening
    - DNS Security
    - Packet Analysis
keywords:
    - LLMNR poisoning
    - mDNS
    - NBT-NS
    - Responder
    - NetNTLMv2
    - name resolution
image: "cover-en.jpg"
toc: true
math: false
links:
  - title: "RFC 4795 — Link-Local Multicast Name Resolution (LLMNR)"
    description: The LLMNR specification, which resolves names via multicast on the local link.
    website: https://www.rfc-editor.org/rfc/rfc4795
  - title: "RFC 6762 — Multicast DNS"
    description: mDNS, used by Bonjour and Avahi for the .local domain.
    website: https://www.rfc-editor.org/rfc/rfc6762
  - title: "RFC 1002 — NetBIOS over TCP/UDP: Detailed Specifications"
    description: The NBT-NS protocol, ancestor of LLMNR, with resolution via broadcast.
    website: https://www.rfc-editor.org/rfc/rfc1002
  - title: "systemd-resolved(8)"
    description: LLMNR and MulticastDNS options in the systemd resolver.
    website: https://www.freedesktop.org/software/systemd/man/latest/systemd-resolved.service.html
---

## Why it matters

When a host types `\\fileserevr\share` (with a typo), DNS answers `NXDOMAIN`. Many systems don't give up: they ask **everyone** on the local link "who is `fileserevr`?". Any machine can answer, and whoever answers first wins. If the one answering is an attacker, the client happily hands over an **authentication** (NetNTLMv2), thinking it is talking to the server.

The problem is not a bug but the design: LLMNR ([RFC 4795](https://www.rfc-editor.org/rfc/rfc4795)), mDNS ([RFC 6762](https://www.rfc-editor.org/rfc/rfc6762)) and NBT-NS ([RFC 1002](https://www.rfc-editor.org/rfc/rfc1002)) assume the link is trusted and have no authentication of answers at all. It is the same family of implicit trust as [layer 2 attacks]({{< relref "post/layer2-attacks-arp-spoofing" >}}), moved up to the level of names.

## How it works

| Protocol | Transport | Destination | Typical use |
|---|---|---|---|
| LLMNR | UDP/5355 | `224.0.0.252`, `ff02::1:3` | Windows, fallback after DNS |
| mDNS | UDP/5353 | `224.0.0.251`, `ff02::fb` | `.local` domain, Bonjour/Avahi |
| NBT-NS | UDP/137 | subnet broadcast | legacy Windows |

```mermaid
sequenceDiagram
    participant C as Client
    participant D as DNS
    participant X as Attacker
    participant S as Real server
    C->>D: A? fileserevr
    D-->>C: NXDOMAIN
    C->>+X: LLMNR multicast: who is fileserevr?
    X-->>C: that's me (10.0.0.66)
    C->>X: SMB/HTTP with NTLM authentication
    Note over X: captures NetNTLMv2, no server verification
    S--xC: late answer, ignored
```

The requests stay inside the **broadcast domain**: the attacker has to be on the same link (or VLAN), but needs no privileged position.

## The attack

In a lab, with a Linux machine on the same segment as the client, [Responder](https://github.com/lgandx/Responder) answers LLMNR/NBT-NS/mDNS and starts fake SMB/HTTP servers. **Only on networks you control.**

```bash
sudo ./Responder.py -I eth0 -A   # -A: analysis only, no poisoning
sudo ./Responder.py -I eth0      # answers queries and captures authentications
```

Analysis mode (`-A`) is useful first of all to **measure** how much LLMNR/NBT-NS traffic there is on the network. Without `-A` the logs show lines like `[SMB] NTLMv2-SSP Hash : utente::DOMINIO:...`. The hash is not the password, but it can be attacked offline (`hashcat -m 5600`) or relayed to another server if SMB signing is not mandatory.

To watch the phenomenon without poisoning anything, just capture the queries:

```bash
sudo tcpdump -ni eth0 'udp port 5355 or udp port 5353 or udp port 137'
```

## The defence

**1. Turn off the fallbacks.** If internal DNS works, you don't need LLMNR and NBT-NS. On Windows via GPO: *Computer Configuration → Administrative Templates → Network → DNS Client → Turn off multicast name resolution*, and disable NetBIOS over TCP/IP on the adapters. On Linux with systemd-resolved:

```ini {hl_lines=[3,4]}
# /etc/systemd/resolved.conf
[Resolve]
LLMNR=no
MulticastDNS=no
DNSSEC=allow-downgrade
```

**2. Make the captured hash useless.** Mandatory SMB signing and, where possible, disabling NTLM in favour of Kerberos. SMB signing only protects SMB: against relaying to LDAP and HTTP you also need LDAP signing and channel binding. Without relaying, the hash can only be attacked offline, and with long passwords that becomes impractical.

**3. Filter and segment.** Multicast packets stay on the link, but a host should not speak these protocols if it doesn't use them. On a Linux server:

```nft {hl_lines=[4,5]}
table inet filter {
  chain input {
    type filter hook input priority 0; policy drop;
    udp dport { 5355, 137 } drop
    udp dport 5353 ip saddr != 10.0.0.0/24 drop
    ct state established,related accept
  }
}
```

[Small VLANs]({{< relref "post/network-microsegmentation" >}}) reduce who can hear the requests, and [dynamic ARP inspection]({{< relref "post/dhcp-snooping-dynamic-arp-inspection" >}}) makes it harder to pair name poisoning with address poisoning.

**4. Detect.** A host that answers LLMNR queries for names that *don't exist* is almost certainly an attacker. You can create a **honeytoken** (see [honeypots and deception]({{< relref "post/honeypots-and-deception" >}})): a host that now and then looks up a non-existent name and raises an alarm if someone answers, to be sent to the [SIEM]({{< relref "post/siem-log-correlation" >}}).

```bash
# canary: an LLMNR query for a name that does not exist; an answer = poisoning
# (a name without dots: .local names use mDNS; run it from a test host with LLMNR enabled)
resolvectl query --legend=no --protocol=llmnr canary-$RANDOM || true
```

## Lab

In a containerlab lab with three nodes (client, attacker, SMB server) on the same VLAN:

1. On the client, with `LLMNR=yes`, try `smbclient -L //fileserevr -N` and watch the multicast queries with `tcpdump`.
2. Start Responder on the attacker and repeat: where does the authentication end up?
3. Set `LLMNR=no` and `MulticastDNS=no` on the client and repeat. What changes in the queries?

{{< rawhtml >}}
<details><summary>Solution</summary>
<p>At step 1 the client tries DNS first (<code>NXDOMAIN</code>) and then sends a query to <code>224.0.0.252:5355</code>; with no attacker nobody answers and the command fails. At step 2 Responder answers first with its own IP, the client opens an SMB connection to the attacker and the log shows a NetNTLMv2 hash with the user that was used. At step 3 the client no longer sends multicast queries: after the <code>NXDOMAIN</code> the command fails straight away and Responder receives nothing. Note: the Windows stack needs the equivalent GPO and NetBIOS disabled, otherwise it falls back to NBT-NS.</p>
</details>
{{< /rawhtml >}}

## Conclusion

LLMNR, mDNS and NBT-NS are convenient on a home network and dangerous on a corporate one: their only "security" is trust in the link. Turning them off costs one GPO, and what is left (internal DNS, Kerberos, SMB signing) is easier to verify.

**Next in the series:** another deep dive on the network perimeter · [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
