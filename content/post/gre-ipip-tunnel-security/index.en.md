---
title: "GRE and IP-in-IP tunnels: why they are not a VPN and how to secure them"
description: "GRE and IP-in-IP encapsulate without authenticating or encrypting: outer header spoofing, anti-spoofing filter bypass and the kernel's default tunnels. How to defend them with IPsec, nftables and sysctl."
slug: "gre-ipip-tunnel-security"
date: 2026-12-11T09:00:00+02:00
lastmod: 2026-12-11T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - VPN
    - Firewall
    - Hardening
    - Linux
keywords:
    - GRE
    - IP-in-IP
    - tunnel
    - IPsec
    - encapsulation
    - spoofing
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 2784 — Generic Routing Encapsulation (GRE)"
    description: Definition of GRE; the Security Considerations section admits there is no authentication and suggests IPsec.
    website: https://www.rfc-editor.org/rfc/rfc2784
  - title: "RFC 2890 — Key and Sequence Number Extensions to GRE"
    description: The Key field is not a security mechanism, only a flow identifier.
    website: https://www.rfc-editor.org/rfc/rfc2890
  - title: "RFC 2003 — IP Encapsulation within IP"
    description: The IP-in-IP tunnel (protocol 4) and TTL handling.
    website: https://www.rfc-editor.org/rfc/rfc2003
  - title: "RFC 4301 — Security Architecture for the Internet Protocol"
    description: The IPsec architecture used to protect encapsulated traffic.
    website: https://www.rfc-editor.org/rfc/rfc4301
---

## Why it matters

GRE ([RFC 2784](https://www.rfc-editor.org/rfc/rfc2784)) and IP-in-IP ([RFC 2003](https://www.rfc-editor.org/rfc/rfc2003)) are everywhere: they connect sites, carry multicast and dynamic routing, and serve as the base for overlays such as [VXLAN]({{< relref "post/vxlan-evpn-overlay-security" >}}) and for many SD-WAN setups. The problem is that many people treat them as a "VPN": they are not. They don't encrypt, don't authenticate the peer, don't protect against replay. Anyone who can send an IP packet with protocol 47 (GRE) or 4 (IP-in-IP) to the endpoint **injects traffic into the internal network**, stepping over the perimeter controls. This ties in with [BCP 38 and uRPF]({{< relref "post/anti-spoofing-bcp38-urpf" >}}) and with the differences between [IPsec and WireGuard]({{< relref "post/ipsec-vs-wireguard" >}}).

## How it works

The tunnel puts an *outer* IP header in front of the original (*inner*) packet. The endpoint strips the outer one and routes the inner one as if it had arrived on the tunnel interface. The only "check" is that the outer header has the expected source and destination, which are two addresses an attacker can forge.

```mermaid
sequenceDiagram
    participant A as Attacker (spoof src = peer)
    participant E as GRE endpoint (203.0.113.1)
    participant L as Internal LAN
    A->>E: IP(src=198.51.100.7, dst=203.0.113.1, proto=47) / GRE / IP(src=10.0.0.5, dst=10.1.1.10)
    E->>E: decapsulates: no authentication
    E->>L: forwards inner 10.0.0.5 → 10.1.1.10
    Note over A,L: the reply doesn't come back to the attacker (blind attack),<br/>but UDP, DNS and one-way commands work
```

The overhead reduces the usable MTU. With a 20-byte outer IPv4 header and a 4-byte GRE header (8 with `Key`, [RFC 2890](https://www.rfc-editor.org/rfc/rfc2890)):

$$\text{MTU}_{inner} = M - 20 - h_{GRE}, \qquad M = 1500,\ h_{GRE}=4 \Rightarrow 1476$$

If you add ESP in transport mode (about 36 bytes between header, IV, padding and ICV with AES-GCM), the MTU drops to about 1440: a wrong value leads to fragmentation, see [IP fragmentation]({{< relref "post/ip-fragmentation-attacks" >}}).

## The attack

GRE's `Key` field **is not** a password: it's sent in the clear and is used to tell flows apart. An attacker who knows (or guesses) the peers' addresses builds the packet with scapy:

```python
from scapy.all import IP, GRE, UDP, DNS, DNSQR, send

inner = IP(src="10.0.0.5", dst="10.1.1.10") / UDP(dport=53) / DNS(rd=1, qd=DNSQR(qname="intranet.corp"))
outer = IP(src="198.51.100.7", dst="203.0.113.1") / GRE(key_present=1, key=42)
send(outer / inner, iface="eth0")
```

The perimeter firewall only sees protocol 47 going to an authorised endpoint and lets it through; the `rp_filter` check on the inner packet doesn't fire if the route to `10.0.0.5` goes through `gre1` anyway. A second problem concerns the Linux kernel: loading the `ipip`, `sit`, `ip6_tunnel` or `ip_gre` modules creates fallback devices (`tunl0`, `sit0`, `gre0`) that **decapsulate packets from any source** to any local destination, even if no tunnel is configured.

```bash
$ lsmod | grep -E 'ipip|ip_gre'
$ ip -d link show tunl0
$ sysctl net.core.fb_tunnels_only_for_init_net
```

## The defence

Three layers, to be combined: encrypt and authenticate the tunnel, filter the protocols, close the fallbacks.

**1. IPsec over GRE** (transport mode, strongSwan), so only whoever holds the key can inject traffic:

```ini
# /etc/swanctl/swanctl.conf
connections {
  gre-protect {
    local_addrs  = 203.0.113.1
    remote_addrs = 198.51.100.7
    proposals    = aes256gcm16-prfsha384-ecp384
    local  { auth = psk; id = hq }
    remote { auth = psk; id = branch }
    children {
      gre {
        mode = transport
        local_ts  = 203.0.113.1[gre]
        remote_ts = 198.51.100.7[gre]
        esp_proposals = aes256gcm16-ecp384
        start_action = start
      }
    }
  }
}
```

**2. nftables**: protocols 47 and 4 only from the peer, ESP/IKE allowed, everything else dropped:

```nft {hl_lines=[4,5,8]}
table inet tunnel_guard {
  chain input {
    type filter hook input priority 0; policy accept;
    ip saddr 198.51.100.7 ip protocol { gre, esp } accept
    udp dport { 500, 4500 } ip saddr 198.51.100.7 accept
    ip protocol { gre, ipip, ipv6 } counter log prefix "tunnel-drop " drop
  }
  chain forward {
    type filter hook forward priority 0; policy drop;
    iifname "gre1" ip saddr 10.0.0.0/24 ip daddr 10.1.1.0/24 tcp dport 443 accept
    ct state established,related accept
  }
}
```

With IPsec in transport mode the most robust rule is to accept GRE **only if it arrived via ESP**: in nftables you use `meta ipsec exists` together with the protocol match. **3. Sysctl**: no fallback tunnels, and `rp_filter` enabled on the tunnel interface.

```bash
# /etc/sysctl.d/90-tunnels.conf
net.core.fb_tunnels_only_for_init_net = 2
net.ipv4.conf.all.rp_filter = 1
net.ipv4.conf.gre1.rp_filter = 1
```

Finally, if the only goal is to encrypt between two sites, consider going straight to [WireGuard]({{< relref "post/wireguard-vpn" >}}), which authenticates by public key. For larger overlays, [OpenSASE](https://github.com/yuky2020/opensase) shows an approach with authenticated tunnels.

## Lab

With two namespaces and `ip netns`, create a GRE tunnel between `ns-a` and `ns-b`, then from a third namespace `ns-x` use scapy to send a GRE packet with a forged `src`.

1. Show that the inner packet reaches `ns-b`.
2. Add the nftables rule that prevents it **without** IPsec.
3. Explain why rule 2 is not enough against an attacker who really controls the peer's address.

{{< rawhtml >}}
<details><summary>Solution</summary>
<p>1. With <code>ip netns exec ns-b tcpdump -ni gre1 icmp</code> you see the inner packet arriving, and <code>ip -s link show gre1</code> increments the RX packets: the decapsulator doesn't check who sent the outer header.</p>
<p>2. <code>nft add rule inet tunnel_guard input ip saddr != 198.51.100.7 ip protocol gre drop</code> blocks the attacker who doesn't have the peer's IP.</p>
<p>3. The source address filter is a check of <em>origin</em>, not of <em>identity</em>: if the attacker is on the same segment or behind a router that doesn't apply BCP 38, they forge the outer header and get through. Only IPsec (or WireGuard) ties the packet to a secret key.</p>
</details>
{{< /rawhtml >}}

## Conclusion

GRE and IP-in-IP are great for **transport** and terrible for **protection**. Practical rules: never expose protocol 47/4 to the Internet without IPsec, accept tunnels only from known peers, disable the kernel's fallback tunnels, and apply in `forward` the same policies you would apply to a LAN. An unencrypted tunnel is still a cable: whoever manages to plug into it gets through.
