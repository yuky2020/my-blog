---
title: "Anti-spoofing: BCP 38, uRPF and source address filtering"
description: "Without checks on the source address, anyone can pretend to be someone else: it is the fuel for reflection and DDoS attacks. How ingress filtering (BCP 38) and Unicast Reverse Path Forwarding work, how to test for spoofing, and how to configure them with nftables, Linux and Cisco."
slug: "anti-spoofing-bcp38-urpf"
date: 2026-10-23T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - Hardening
    - Firewall
    - Linux
keywords:
    - BCP 38
    - uRPF
    - IP spoofing
    - ingress filtering
    - rp_filter
    - MANRS
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 2827 (BCP 38) — Network Ingress Filtering"
    description: "The foundational document against source address spoofing in DoS attacks."
    website: https://www.rfc-editor.org/rfc/rfc2827
  - title: "RFC 3704 (BCP 84) — Ingress Filtering for Multihomed Networks"
    description: "Strict, feasible-path and loose uRPF, along with their limits in multihomed networks."
    website: https://www.rfc-editor.org/rfc/rfc3704
  - title: "RFC 8704 — Enhanced Feasible-Path uRPF"
    description: "The evolution of feasible-path uRPF for ISPs with customer/provider relationships."
    website: https://www.rfc-editor.org/rfc/rfc8704
  - title: "MANRS — Mutually Agreed Norms for Routing Security"
    description: "The initiative that includes anti-spoofing among the baseline actions for network operators."
    website: https://www.manrs.org/
---

## Why it matters

IP does not verify who writes the source address: the `Source Address` field is simply declared by the sender. Almost every *reflection* attack relies on this. In [DDoS amplification]({{< relref "post/ddos-anatomy-and-mitigation" >}}) or [NTP abuse]({{< relref "post/ntp-security-nts" >}}), the attacker sends small requests with the source set to the victim; the server replies to the victim with traffic $A$ times larger, where $A = B_{\text{risposta}} / B_{\text{richiesta}}$. SYN floods, idle scans and bypassing IP-based ACLs all use forged source addresses as well.

The fix is over twenty years old (BCP 38, RFC 2827) and is still deployed unevenly: as long as a single ISP or data centre lets packets leave with a forged source, it remains everyone's problem.

## How it works

The idea is simple: every *ingress* point into a network only accepts packets whose source address makes sense for that point. A customer with the prefix `203.0.113.0/24` should never emit any other source addresses. In set notation, interface $i$ accepts a packet with source $s$ only if $s \in P_i$, where $P_i$ is the set of legitimate prefixes reachable via $i$. The approaches differ in how $P_i$ is built:

| Mode | Rule | When to use it |
|---|---|---|
| Static ACL (BCP 38) | manual list of the customer's prefixes | access edge, single prefix |
| uRPF strict | the route to $s$ must exit through $i$ | singlehomed, symmetric networks |
| uRPF feasible-path | $s$ is reachable via $i$ even on an alternate path | multihoming |
| uRPF loose | $s$ exists in the FIB on any interface | transit, drops only bogons and unrouted space |

```mermaid
flowchart LR
    A[Incoming packet on eth1<br/>src = 198.51.100.7] --> B{Lookup 198.51.100.7<br/>in FIB}
    B -- "route via eth1" --> C[Strict OK: forward]
    B -- "route via eth2" --> D[Strict: DROP<br/>Loose: forward]
    B -- "no route" --> E[Strict and Loose: DROP]
```

The advantage of uRPF is that it reuses the forwarding table, so there are no manual lists to maintain. The risk is *asymmetric routing*: if the legitimate reply comes back over a different link, strict mode drops good traffic.

## The attack

Checking whether your own network lets you send packets with a forged source is straightforward (only on networks you administer):

```bash
# send a SYN with a forged source; check on another machine whether it arrives
sudo hping3 -S -p 80 -a 192.0.2.99 -c 3 203.0.113.50

# alternative using scapy
python3 -c "from scapy.all import *; send(IP(src='192.0.2.99', dst='203.0.113.50')/ICMP(), count=3)"

# receiving side: does it arrive with the forged source?
sudo tcpdump -ni eth0 'icmp and src host 192.0.2.99'
```

If the packet gets through, your upstream is not filtering. CAIDA's Spoofer project measures the same thing at Internet scale. The real-world impact is reflection: the attacker sets the source to the victim and uses an open resolver as a mirror, getting a 30-50× ratio on DNS with large responses. A single 10 Mbit/s connection can turn into roughly 0.5 Gbit/s hitting the victim.

## The defence

On a Linux host or router, uRPF is controlled by the `rp_filter` parameter (1 = strict, 2 = loose); on top of that, you drop bogons with nftables:

```bash {hl_lines=[2,3,6]}
# /etc/sysctl.d/90-antispoof.conf
net.ipv4.conf.all.rp_filter = 1
net.ipv4.conf.default.rp_filter = 1
net.ipv4.conf.all.log_martians = 1
# loose if routing is asymmetric
net.ipv4.conf.wan0.rp_filter = 2
```

```nft {hl_lines=[5,7,9]}
table inet antispoof {
    set bogons4 { type ipv4_addr; flags interval;
        elements = { 0.0.0.0/8, 127.0.0.0/8, 169.254.0.0/16, 192.0.2.0/24, 224.0.0.0/3 } }
    chain prerouting {
        type filter hook prerouting priority -300; policy accept;
        iifname "wan0" ip saddr { 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16 } counter drop
        iifname "wan0" ip saddr @bogons4 counter drop
        # LAN side must only send out its own prefix (BCP 38)
        iifname "lan0" ip saddr != { 0.0.0.0, 10.10.0.0/24 } counter drop   # 0.0.0.0: DHCP requests
        iifname "wan0" ip saddr 203.0.113.0/24 counter drop
    }
}
```

The highlighted lines drop private addresses and bogons on the WAN side, enforce the right source prefix on the LAN side (the part that protects the rest of the Internet), and block *your own* addresses arriving from outside (the classic "land" trick). On ISP and campus routers, the equivalent is:

```text
interface GigabitEthernet0/1
 ip verify unicast source reachable-via rx allow-self-ping
! feasible-path / loose: reachable-via any
```

Using `reachable-via any` selects loose mode, which fits transit links. The same principle applies to IPv6 with `ipv6 verify unicast source reachable-via rx`. On access networks, pair this with [DHCP snooping and IP Source Guard]({{< relref "post/dhcp-snooping-dynamic-arp-inspection" >}}), which binds port, MAC and IP at Layer 2. You measure whether it works through counters: a `counter` ticking up on `iifname "lan0"` means a compromised host is trying to forge its source address, which is an event worth feeding into your [SIEM]({{< relref "post/siem-log-correlation" >}}).

## Lab

With two containers on separate bridges and a Linux router in between (`lan0` = 10.10.0.0/24, `wan0`):

1. From the client, send `hping3 -S -a 192.0.2.99 -c 3` to a host behind `wan0` and watch with `tcpdump` on the WAN side.
2. Apply the rule `iifname "lan0" ip saddr != 10.10.0.0/24 counter drop` and repeat: what happens to the counter?
3. With `rp_filter=1`, make routing asymmetric (two return paths): which legitimate packet gets dropped and which setting fixes it?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li>Without filters, the router forwards the traffic and <code>tcpdump</code> sees the SYN packets with source 192.0.2.99, which does not belong to the LAN.</li>
<li>After adding the rule, no packets reach the WAN side and the counter (<code>nft list ruleset</code>) increases by 3. The test shows that filtering belongs at ingress, close to the source.</li>
<li>In strict mode, return traffic arriving on a different interface from the one listed in the FIB is dropped (it shows up in <code>dmesg</code> with <code>log_martians</code>). You fix it with <code>rp_filter=2</code> (loose) or feasible-path on multihomed links.</li>
</ol>
</details>
{{< /rawhtml >}}

## Conclusion

Anti-spoofing is a public good: it costs very little to deploy and mostly protects everyone else. Practical rule of thumb: ACLs or strict uRPF on access edges, feasible-path or loose on transit links, bogon filtering everywhere, and counters sent to the SIEM. Implementing it also ticks one of the baseline actions of MANRS.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
