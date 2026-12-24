---
title: "Port knocking and Single Packet Authorization: hiding SSH behind the firewall"
description: "A closed port cannot be scanned or attacked. How port knocking and Single Packet Authorization work, why the classic knock is replayable, how to implement it with nftables and how fwknop makes it robust with HMAC and AES."
slug: "port-knocking-spa"
date: 2026-10-14T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Firewall
    - Hardening
    - Linux
keywords:
    - port knocking
    - Single Packet Authorization
    - fwknop
    - nftables
    - SSH
    - attack surface
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "fwknop — Single Packet Authorization"
    description: "The reference project for SPA on Linux, with documentation on fwknopd and the packet format."
    website: https://www.cipherdyne.org/fwknop/
  - title: "nftables wiki — Sets"
    description: "Dynamic sets with timeouts, the basis for implementing a knock sequence in nftables."
    website: https://wiki.nftables.org/wiki-nftables/index.php/Sets
  - title: "RFC 2104 — HMAC: Keyed-Hashing for Message Authentication"
    description: "The mechanism that authenticates the SPA packet and prevents forging it."
    website: https://www.rfc-editor.org/rfc/rfc2104
  - title: "NIST SP 800-207 — Zero Trust Architecture"
    description: "The model in which SPA is cited as a technique to hide resources until the client is authenticated."
    website: https://csrc.nist.gov/pubs/sp/800/207/final
---

## Why it matters

An SSH service exposed to the Internet is found within minutes and gets continuous brute force. Even with
well done [SSH hardening]({{< relref "post/ssh-hardening" >}}) there is still an attack surface: if tomorrow a
pre-auth vulnerability in the daemon comes out, you are exposed until you patch. The idea of **port knocking** is
to flip the problem: port 22 is **closed to everyone**, and opens only for the IP of whoever proves they
know a secret.

It is a *surface reduction* control, not a replacement for authentication: the scanner sees
nothing, so it has nothing to attack. In [Zero Trust]({{< relref "post/zero-trust-architecture" >}}) language
it is a small example of a "dark service": the resource does not
answer until the client is authenticated.

## How it works

In **port knocking** the client sends packets (SYN) to a sequence of closed ports, in the right order. The
firewall records the attempts (no daemon is listening) and, once the sequence is complete, opens the port
for the source IP for a limited time. **Single Packet Authorization (SPA)** replaces the sequence with
a single encrypted, authenticated UDP packet, verified by a daemon that sniffs the interface.

```mermaid
sequenceDiagram
    participant C as Client
    participant F as Firewall (nftables)
    participant S as sshd
    C->>F: SYN :7000 (drop, set k1)
    C->>F: SYN :8000 (drop, set k2)
    C->>F: SYN :9000 (drop, set ssh_ok, 30s)
    Note over F: Client IP in ssh_ok
    C->>F: SYN :22
    F->>S: accept (ct state new)
    S-->>C: SSH handshake
    Note over F: after 30s new connections are dropped again
```

How much is the sequence worth as a secret? With $k$ ports chosen out of $65535$ possible ones, the entropy is

$$H = k \cdot \log_2(65535) \approx 16k \ \text{bit}$$

With $k=3$ that is about 48 bits: out of reach for online brute force (each attempt takes 3 packets
and the firewall gives no feedback). The real weak point is not guessing but **replay**: the sequence travels
in plaintext, and anyone watching it on the path (public Wi-Fi, ISP, a compromised router) can repeat it from their own IP.

## The attack

The attacker has two routes. The first is passive: capture the traffic to the server and read off
the sequence of ports contacted.

```bash
# sul percorso: quali porte colpisce il client prima di aprire SSH?
tcpdump -ni eth0 'tcp[tcpflags] == tcp-syn and dst host 203.0.113.10' -c 6
# ... > 203.0.113.10.7000: Flags [S]
# ... > 203.0.113.10.8000: Flags [S]
# ... > 203.0.113.10.9000: Flags [S]
```

Then the replay from their own IP, which opens port 22 *for the attacker* (if they share the client's IP, for example
behind the same NAT, there is not even anything to spoof):

```bash
for p in 7000 8000 9000; do nc -z -w1 203.0.113.10 $p; done
ssh utente@203.0.113.10
```

The classic knock has other limits: the sequence is fixed (no nonce), a scan in ascending order
opens ports like 7000, 8000, 9000 by itself (better an unordered sequence), the timing between knocks can be
disturbed, and a random SYN packet cannot be authenticated because it carries no payload. That is why
SPA puts the secret *inside* the packet.

## The defence

**Knock in nftables.** Three dynamic sets with timeouts act as a state machine: each port is accepted
only if the IP is already in the set of the previous stage.

```nft {hl_lines=[2,3,4,9,10,11,12]}
table inet filter {
    set k1     { type ipv4_addr; flags dynamic,timeout; timeout 10s; }
    set k2     { type ipv4_addr; flags dynamic,timeout; timeout 10s; }
    set ssh_ok { type ipv4_addr; flags dynamic,timeout; timeout 30s; }

    chain input {
        type filter hook input priority 0; policy drop;
        ct state established,related accept
        tcp dport 7000 add @k1 { ip saddr } drop
        tcp dport 8000 ip saddr @k1 add @k2 { ip saddr } drop
        tcp dport 9000 ip saddr @k2 add @ssh_ok { ip saddr } drop
        tcp dport 22 ip saddr @ssh_ok ct state new accept
    }
}
```

The 30-second timeout only applies to opening the *new* connection: the established one stays up thanks
to the `established,related` rule, so the window useful to an attacker is short. For details on
conntrack and sets see [stateful firewall with nftables]({{< relref "post/stateful-firewalls-nftables" >}}).

**SPA with fwknop.** The packet contains IP, requested port, timestamp and a random value, encrypted with
AES and authenticated with HMAC (RFC 2104). The server rejects packets with a bad signature and replays of the
same packet, and has no listening port: `fwknopd` reads the packets with libpcap.

```bash
# client: generate the keys and save them in the configuration file
fwknop --key-gen --use-hmac --save-rc-stanza -n gateway -D 203.0.113.10

# client: request access to tcp/22 for your own public IP
fwknop -n gateway -A tcp/22 -R
ssh utente@203.0.113.10
```

```ini {hl_lines=[3,4,5,6]}
# /etc/fwknop/access.conf (server)
SOURCE              ANY
KEY_BASE64          <chiave AES generata da --key-gen>
HMAC_KEY_BASE64     <chiave HMAC generata da --key-gen>
OPEN_PORTS          tcp/22
FW_ACCESS_TIMEOUT   30
```

This applies to both techniques: it is not a standalone defence. Keep it on top of an already hardened SSH (keys only, no
passwords), log the attempts to the [SIEM]({{< relref "post/siem-log-correlation" >}}) and remember that a hidden
service does not disappear for those who already have access to the internal network: there you need
[microsegmentation]({{< relref "post/network-microsegmentation" >}}) and identity.

## Lab

With two containers (or two VMs) and `nftables` on the server:

1. Load the ruleset above and check that `nmap -p 22 <server>` reports `filtered`.
2. Knock the ports in order with `nc -z`, then connect over SSH. How long does the window last?
3. Knock the ports in the **wrong order** (9000, 8000, 7000): does port 22 open? Why?
4. From a third host, record the knock with `tcpdump` and repeat it. What does it show?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li><code>nmap</code> reports <code>filtered</code>: the <code>drop</code> policy does not even answer with an RST, so the scanner cannot tell a closed port from a powered-off host.</li>
<li>For 30 seconds (the <code>timeout</code> of <code>ssh_ok</code>) you can open new connections; <code>nft list set inet filter ssh_ok</code> shows the IP and the remaining time. Established connections are not closed.</li>
<li>No. Port 9000 requires the IP in <code>k2</code>, and <code>k2</code> is only filled after a valid knock on 8000 with the IP in <code>k1</code>. The wrong order does not advance the state machine.</li>
<li>The replay works: the firewall opens the port to the IP that knocked, that is the third host's. It shows that the sequence is a <em>reusable</em> secret. With fwknop the same test fails, because the packet contains a nonce and the server discards duplicates.</li>
</ol>
</details>
{{< /rawhtml >}}

## Conclusion

Port knocking and SPA reduce the attack surface, they do not remove it. The nftables knock is
perfect for a lab and for understanding the state machine; in production fwknop's SPA avoids replay
and forgery at modest operational cost. In both cases the secret that opens the firewall must be treated
like a credential: rotate it, do not write it into shared scripts and monitor who uses it.

**Further reading:** [SSH hardening]({{< relref "post/ssh-hardening" >}}) · [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
