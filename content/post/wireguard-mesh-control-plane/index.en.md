---
title: "WireGuard mesh: whoever hands out the keys controls the network"
description: "In a WireGuard mesh the tunnel is solid, but whoever distributes keys and AllowedIPs decides who is who. How a compromised coordinator steals an IP with one command, and how to defend with a signed peer list."
slug: "wireguard-mesh-control-plane"
date: 2026-12-23T09:00:00+02:00
lastmod: 2026-12-23T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - VPN
    - Zero Trust
    - Attacks
    - Hardening
keywords:
    - WireGuard
    - AllowedIPs
    - cryptokey routing
    - Tailnet Lock
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "WireGuard: Next Generation Kernel Network Tunnel"
    description: "The original whitepaper: cryptokey routing, endpoint roaming and handshake."
    website: https://www.wireguard.com/papers/wireguard.pdf
  - title: "wg(8) — Linux manual page"
    description: "The reference for AllowedIPs, PersistentKeepalive and the syncconf subcommand."
    website: https://man7.org/linux/man-pages/man8/wg.8.html
  - title: "RFC 8445 — Interactive Connectivity Establishment (ICE)"
    description: "The standard method for finding a direct path between two hosts behind NAT."
    website: https://www.rfc-editor.org/rfc/rfc8445.html
  - title: "Tailscale — Tailnet Lock white paper"
    description: "How to take away from the coordination server the power to add nodes on its own."
    website: https://tailscale.com/docs/concepts/tailnet-lock-whitepaper
---

## Why it matters

A [WireGuard]({{< relref "post/wireguard-vpn" >}}) tunnel between two sites is configured by hand: two
public keys, two files, done. With twenty laptops and ten servers you can't any more, and the **mesh** is
born: every node talks directly to every other, without going through a concentrator. The number of tunnels
grows with the square of the nodes:

$$T = \frac{n(n-1)}{2} \qquad n = 30 \Rightarrow T = 435$$

Every tunnel needs a `[Peer]` entry on both sides, so 870 entries to keep consistent. Nobody does it by
hand: you need a **coordinator** that collects the public keys and distributes them. It can be a product
like Tailscale, a self-hosted server or an Ansible playbook.

This is where the risk moves. The coordinator sees neither private keys nor traffic, and for that reason it
is often considered harmless. But it decides *which key corresponds to which IP*, and in WireGuard that is
the entire definition of identity.

## How it works

WireGuard has no users or certificates. It has **cryptokey routing**: a table that maps each public key to
a list of prefixes, the `AllowedIPs`. The same table works in both directions:

- **outbound** it's a routing table: the packet for `10.9.0.1` is encrypted for the peer that owns that IP;
- **inbound** it's an ACL: a decrypted packet is accepted only if its inner source belongs to the peer that
  sent it.

The protocol guarantees that whoever answers from `10.9.0.1` holds the associated key. It can't know
whether the association is the *right* one: it trusts whoever wrote the table.

```mermaid
flowchart TD
    C["Coordinator<br/>public keys, AllowedIPs, endpoints"]
    A["Node A<br/>10.9.0.1"]
    B["Node B<br/>10.9.0.2"]
    C -.->|control plane| A
    C -.->|control plane| B
    A <-->|encrypted tunnel| B
```

The coordinator also distributes the **endpoints**, meaning the public addresses. If two nodes are behind
NAT, each discovers its own external address with STUN and then both send packets to each other at the
same moment, so each NAT creates the outbound mapping: this is *hole punching*, standardised in ICE
(RFC 8445). When it fails, traffic goes through a relay. The relay
forwards packets that are already encrypted end to end, but it sees the metadata: who talks to whom, when
and how much.

## The attack

The attacker has compromised the coordinator, or the pipeline that generates the files. They can't decrypt
anything already flowing, but they can send B a new peer. One detail makes the attack clean: in WireGuard a
prefix belongs to **only one peer per interface**. Assigning it to another takes it away from the previous
one, with no errors or warnings.

```bash
# On B: 10.9.0.1 belongs to A, then the compromised coordinator hands out one extra peer
wg set wg0 peer "$ROGUE_PUB" allowed-ips 10.9.0.1/32 endpoint 192.0.2.3:51820

# A is still listed, but with no addresses
wg show wg0 allowed-ips
# <rogue key>  10.9.0.1/32
# <A's key>    (none)
```

From now on every connection from B to `10.9.0.1` ends up at the attacker, flawlessly encrypted and
authenticated. A `ping` gets a reply, and the real A no longer reaches B: its packets still decrypt, but
the source `10.9.0.1` is no longer its own and they get dropped. If the attacker repeats the operation on A
in B's place, they sit in the middle and can forward traffic in both directions.

It's the equivalent of [ARP spoofing]({{< relref "post/layer2-attacks-arp-spoofing" >}}) one level up: the
cryptography is intact, what's false is the table that says whom to talk to. The only protection left is
whatever sits above, like SSH host key verification or [mTLS]({{< relref "post/mtls-service-to-service" >}}).

## The defence

### Sign the peer list

The coordinator must be able to *carry* the list, not *decide* it. The signature is applied elsewhere, with
a key that doesn't exist on the coordinator, and every node verifies it before applying. Tailscale calls
this idea **Tailnet Lock**: trusted nodes sign the keys of new nodes, and the others reject unsigned ones.
In a self-managed mesh, `ssh-keygen -Y` and a single file for everyone are enough:

```ini
# serial: 42
[Peer]
PublicKey = <chiave pubblica di A>
AllowedIPs = 10.9.0.1/32
Endpoint = 192.0.2.1:51820
# ... one [Peer] section for every other node
```

The administrator signs it from their own workstation with
`ssh-keygen -Y sign -f mesh_admin -n wg-mesh peers.conf`. On every node, as root, this script replaces
applying the configuration directly:

```bash {hl_lines=["11-12","16-17"]}
#!/usr/bin/env bash
# Usage: wg-mesh-apply peers.conf   (signature expected in peers.conf.sig)
set -euo pipefail
umask 077
DIR=/etc/wireguard/mesh
IFACE=wg0

tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cp "$1" "$tmp/peers"; cp "$1.sig" "$tmp/peers.sig"

ssh-keygen -Y verify -f "$DIR/allowed_signers" -I mesh-admin \
    -n wg-mesh -s "$tmp/peers.sig" < "$tmp/peers"

new=$(sed -n '1s/^# serial: \([0-9]\{1,\}\)$/\1/p' "$tmp/peers")
old=$(cat "$DIR/serial" 2>/dev/null || echo 0)
[ -n "$new" ] && [ "$new" -gt "$old" ] ||
    { echo "serial non valido: ${new:-assente} <= $old" >&2; exit 1; }

cat "$DIR/interface.conf" "$tmp/peers" > "$tmp/full"
wg syncconf "$IFACE" "$tmp/full"
echo "$new" > "$DIR/serial"
```

The highlighted lines are the two checks. The first rejects a tampered list. The second rejects a list that
is *authentic but old*: without the serial number, the coordinator could replay yesterday's version and
readmit a stolen, already revoked laptop. `interface.conf` holds the `[Interface]` section with the private
key, which never leaves the node; `allowed_signers` has a single line,
`mesh-admin namespaces="wg-mesh" ssh-ed25519 AAAA...`.

`wg syncconf` applies only the differences, without interrupting active sessions. One limit remains: a
hostile coordinator can *not deliver* updates. So it's worth having an alarm for nodes whose serial lags
behind.

### Filter inside the mesh

Being in the mesh must not mean reaching everything. `AllowedIPs` binds an IP to a key but knows nothing
about ports: those are the job of [nftables]({{< relref "post/stateful-firewalls-nftables" >}}), which here
can trust the source IP because WireGuard has already verified it.

```nft {hl_lines=[5,6]}
table inet mesh {
    chain input {
        type filter hook input priority filter; policy accept;
        iifname "wg0" ct state established,related accept
        iifname "wg0" ip saddr 10.9.0.1 tcp dport 22 accept
        iifname "wg0" counter drop
    }
    chain forward {
        type filter hook forward priority filter; policy accept;
        iifname "wg0" oifname "wg0" counter drop
    }
}
```

From `10.9.0.1` only SSH is accepted, the rest is dropped and counted. The `forward` chain stops the node
from bridging two other peers. The rule has to be written on every node, and that's the point: with local
filtering a compromised node doesn't inherit access to the whole network, as in
[microsegmentation]({{< relref "post/network-microsegmentation" >}}).

An open example worth studying is [OpenSASE](https://github.com/yuky2020/opensase), which derives a hybrid post-quantum
pre-shared key for every WireGuard tunnel and distributes control-plane-signed policies to the nodes.

## Lab

Three namespaces (`a`, `b`, `x`) connected by a bridge, with WireGuard on `192.0.2.1-3` and port 51820:

1. Configure the tunnel between `a` (10.9.0.1) and `b` (10.9.0.2) and check the `ping`. Then assign
   `10.9.0.1` to `x` as well and, on `b`, add its peer as in the attack. Who answers `b`'s `ping`?
2. Apply on `b` a signed list with serial 42. Then replace a key in the file, keeping the old signature,
   and try again.
3. Properly sign a list with serial 41 and apply it. Why is it rejected if the signature is valid?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li><code>x</code> answers: <code>tcpdump -ni wg0 icmp</code> in its namespace shows <code>b</code>'s echo
requests. The <code>ping</code> from <code>a</code> to <code>b</code> instead loses 100% of packets, and
<code>wg show wg0 allowed-ips</code> on <code>b</code> reports <code>(none)</code> next to <code>a</code>'s
key. That <code>(none)</code> is an excellent indicator to monitor.</li>
<li>The first list passes with <code>Good "wg-mesh" signature for mesh-admin</code>, and the rogue peer
disappears because <code>syncconf</code> removes whatever isn't in the list. The second stops with
<code>Signature verification failed: incorrect signature</code>: <code>set -e</code> stops the script
before touching the interface.</li>
<li>The signature proves who wrote the list, not that it's the latest one. The script answers
<code>serial non valido: 41 &lt;= 42</code> and blocks the rollback.</li>
</ol>
</details>
{{< /rawhtml >}}

## Conclusion

WireGuard solves the channel problem well and deliberately leaves out key distribution. In a mesh, that
left-out job becomes the real perimeter: whoever writes the `AllowedIPs` assigns identities. Three measures
put the coordinator back in the postman's role: a list signed elsewhere, a serial number against rollback,
local filtering on every node. The same question applies to any managed VPN: if the coordination server
turned hostile tomorrow, what could it add to your network?

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
