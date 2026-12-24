---
title: "SNMP and security: from community strings to SNMPv3 with authentication and encryption"
description: "SNMP v1/v2c protects access with a cleartext password over UDP. How the management plane works, how to enumerate a device with snmpwalk, how GETBULK amplification is abused and how to secure it with SNMPv3 (USM), restricted views and nftables."
slug: "snmp-security-snmpv3"
date: 2026-10-27T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - Hardening
    - Linux
    - Firewall
keywords:
    - SNMP
    - SNMPv3
    - community string
    - USM
    - snmpwalk
    - management plane
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 3411 — An Architecture for Describing SNMP Management Frameworks"
    description: "The SNMPv3 architecture: engine, security model, access control (VACM) and PDUs."
    website: https://www.rfc-editor.org/rfc/rfc3411
  - title: "RFC 3414 — User-based Security Model (USM) for SNMPv3"
    description: "Authentication (HMAC), privacy (encryption), key localization and replay protection with engine boots/time."
    website: https://www.rfc-editor.org/rfc/rfc3414
  - title: "RFC 3826 — The AES Cipher Algorithm in the SNMP USM"
    description: "Adds AES-128 in CFB mode as a privacy protocol for USM."
    website: https://www.rfc-editor.org/rfc/rfc3826
  - title: "Net-SNMP — snmpd.conf"
    description: "Official configuration manual of the Net-SNMP agent (createUser, rouser, view, agentaddress)."
    website: http://www.net-snmp.org/docs/man/snmpd.conf.html
---

## Why it matters

Every switch, router, firewall, UPS and printer speaks SNMP. It's the protocol with which the monitoring system
reads counters, routing and ARP tables, and with which, if access is writable, it changes the configuration.
So it's the **management plane** par excellence: whoever controls it sees the topology and can often modify it.
Yet SNMPv1 and v2c authenticate with a *community string*: a word, often `public` or `private`, sent
in clear over UDP/161. No user, no encryption, no replay protection.

It's the classic target of [threat modeling]({{< relref "post/threat-modeling-networks" >}}): a forgotten
surface, high privileges, weak credentials. If you've already seen how [layer 2]({{< relref "post/vlan-hopping-and-switch-hardening" >}})
access is protected, SNMP is the same lesson applied to the
management plane.

## How it works

A **manager** queries an **agent** that exposes a tree of objects, the MIB, addressed by OIDs
(e.g. `1.3.6.1.2.1.1.5.0` is `sysName`). The main operations are GET, GETNEXT, GETBULK (v2c+), SET and the
TRAP/INFORM notifications that the agent sends to UDP/162.

```mermaid
flowchart LR
    NMS[NMS / Monitoring] -- "GET / GETBULK / SET (UDP 161)" --> A[Agent on switch]
    A -- "Response" --> NMS
    A -. "TRAP / INFORM (UDP 162)" .-> NMS
    A --- MIB[(MIB: interfaces, ARP, routing, config)]
```

SNMPv3 (RFC 3411) separates the **security model** from access control. The **User-based Security Model** (RFC 3414)
defines three levels:

| Level | Authentication | Encryption | Use |
|---|---|---|---|
| `noAuthNoPriv` | username only | no | avoid |
| `authNoPriv` | HMAC | no | integrity without confidentiality |
| `authPriv` | HMAC | AES (RFC 3826) | the level to use |

The user's password never travels: it is turned into a key $K_u$ and then **localised** on the destination
engine, so that compromising one agent doesn't reveal keys valid for the others:

$$K_{ul} = H\big(K_u \,\|\, \text{engineID} \,\|\, K_u\big)$$

Every message carries `engineBoots` and `engineTime`: the agent discards those outside a 150-second window,
which blocks replays (and makes the [clock]({{< relref "post/ntp-security-nts" >}}) a dependency once again).

## The attack

**Enumeration.** With a guessed community you can read everything. In the lab (agent `10.10.0.2`):

```bash
# search for valid communities with a wordlist (UDP, fast)
onesixtyone -c communities.txt 10.10.0.2

# dump the whole MIB-2 and the interesting tables
snmpwalk -v2c -c public 10.10.0.2 1.3.6.1.2.1
snmpwalk -v2c -c public 10.10.0.2 1.3.6.1.2.1.4.22     # ARP table
snmpwalk -v2c -c public 10.10.0.2 1.3.6.1.2.1.4.21     # routing table
```

You get hostnames, software versions, interfaces, ARP neighbours, sometimes running processes and
command line arguments (`hrSWRunParameters`) containing passwords. If the `private` community is
writable, an `snmpset` can change `sysName`, shut down interfaces or, on some devices,
modify the configuration.

**Amplification.** A GETBULK costs a few bytes and produces large responses, and UDP allows source
spoofing. The amplification factor is

$$A = \frac{B_{\text{risposta}}}{B_{\text{richiesta}}}$$

with requests of ~60 bytes and responses on the order of a kilobyte you get $A$ in the tens: an agent
exposed on the Internet becomes a [DDoS]({{< relref "post/ddos-anatomy-and-mitigation" >}}) reflector. The
network countermeasure is [anti-spoofing]({{< relref "post/anti-spoofing-bcp38-urpf" >}}); the agent's one is not
answering anyone who isn't authorised.

## The defence

Three moves: switch to SNMPv3 `authPriv`, limit what each user can read with *views*, restrict who
can reach UDP/161. With Net-SNMP:

```bash
# create the user (writes to /var/lib/snmp/snmpd.conf and removes it from /etc)
systemctl stop snmpd
net-snmp-create-v3-user -ro -A 'AuthPassphrase-lunga' -a SHA \
                        -X 'PrivPassphrase-lunga' -x AES monitor
```

```conf {hl_lines=[2,5,8]}
# /etc/snmp/snmpd.conf
agentaddress udp:10.10.0.2:161
view  sola_lettura  included  .1.3.6.1.2.1.1
view  sola_lettura  included  .1.3.6.1.2.1.2
rouser monitor priv -V sola_lettura
# no v1/v2c community, no rwuser
sysLocation  "lab-rack-1"
trapsess -v3 -l authPriv -u monitor -a SHA -A 'AuthPassphrase-lunga' -x AES -X 'PrivPassphrase-lunga' 10.10.0.10
```

The highlighted lines do the work: the agent listens only on the management IP, the user requires `priv`
(authentication **and** encryption) and is confined to the `sola_lettura` view (`system` and `interfaces`, not ARP or
routing). `trapsess -v3` also encrypts notifications: the more common `trapsink` would send them in SNMPv1, with the community in clear.
The file contains the passphrases, so protect it with `chmod 600`. Verify from the manager:

```bash
snmpwalk -v3 -l authPriv -u monitor -a SHA -A 'AuthPassphrase-lunga' \
         -x AES -X 'PrivPassphrase-lunga' 10.10.0.2 1.3.6.1.2.1.1
snmpwalk -v2c -c public 10.10.0.2 1.3.6.1.2.1.1      # must time out
```

Then the network filter, with the same approach as [stateful firewalls]({{< relref "post/stateful-firewalls-nftables" >}}):

```bash
nft add table inet mgmt
nft add chain inet mgmt in '{ type filter hook input priority 0; policy accept; }'
nft add rule  inet mgmt in ip saddr 10.10.0.10 udp dport 161 accept
nft add rule  inet mgmt in udp dport 161 counter drop
```

On Cisco, the same idea is expressed with an ACL applied to the SNMP group (`snmp-server group ... v3 priv access`).
Finally, SNMP traffic goes in the dedicated management segment and `authenticationFailure` events go to the
[SIEM]({{< relref "post/siem-log-correlation" >}}).

## Lab

With containerlab, an `agent` node (Net-SNMP on Alpine/Debian) and an `attacker` node connected to the same OVS bridge.

1. Start the agent with `rocommunity public` and run `snmpwalk -v2c`: how many rows does the ARP table return?
2. Capture with `tcpdump -A -i eth1 udp port 161` and find the community in the payload.
3. Reconfigure the agent as above and repeat exercise 2: what do you see in the payload?
4. Repeat the v3 `snmpwalk` with `-l authNoPriv`: why does it fail?

{{< rawhtml >}}
<details><summary>Solution</summary>

1. One row per ARP neighbour of the node, plus the interface entries: the whole local topology in one command.
2. The string `public` appears in ASCII in the PDU: anyone on the path can read it and reuse it.
3. With `authPriv` the PDU is encrypted (AES): you see only `msgAuthoritativeEngineID`, the username and the opaque payload.
4. The user was created with privacy; `rouser monitor priv` demands `authPriv`, so lower levels are rejected
   with `Unsupported security level`.
5. Bonus: the request for the ARP table (`.1.3.6.1.2.1.4.22`) with the v3 user returns `No Such Object`,
   because it is outside the view.

</details>
{{< /rawhtml >}}

## Conclusion

SNMP is useful and isn't going away: the goal is to reduce it to an authenticated, encrypted, read-only channel that
only one manager accesses. Practical rules: no v1/v2c, no `rwuser` unless strictly necessary, minimal views, ACLs on the
management plane, monitoring of authentication failures. In many modern environments telemetry is moving to
gNMI/streaming, but as long as OIDs and communities exist, it's worth closing this door.

**Next in the series:** more deep dives on the management plane · [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
