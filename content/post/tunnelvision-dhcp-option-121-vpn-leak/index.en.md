---
title: "TunnelVision: when DHCP routes traffic outside the VPN"
description: "A hostile DHCP server can send your traffic out in the clear while the VPN still shows as connected. How option 121 works (CVE-2024-3661), why the most specific route beats the tunnel, and how to defend with policy routing, nftables and network namespaces."
slug: "tunnelvision-dhcp-option-121-vpn-leak"
date: 2026-12-28T09:00:00+02:00
lastmod: 2026-12-28T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - VPN
    - Attacks
    - Hardening
    - Linux
keywords:
    - TunnelVision
    - CVE-2024-3661
    - DHCP option 121
    - VPN leak
    - WireGuard
    - network namespace
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 3442 — The Classless Static Route Option for DHCPv4"
    description: "The option 121 specification: route format and relationship with the Router option."
    website: https://datatracker.ietf.org/doc/html/rfc3442
  - title: "Leviathan Security — TunnelVision (CVE-2024-3661)"
    description: "The original research: technique, affected systems and countermeasures."
    website: https://www.leviathansecurity.com/blog/tunnelvision
  - title: "leviathansecurity/TunnelVision"
    description: "The researchers' repository, with the material to reproduce the attack in a lab."
    website: https://github.com/leviathansecurity/TunnelVision
  - title: "WireGuard — Routing & Network Namespace Integration"
    description: "Routing solutions for WireGuard, from plain routes to namespaces."
    website: https://www.wireguard.com/netns/
---

## Why it matters

You join a hotel Wi-Fi, turn on the VPN and the icon goes green. From then on the local network should
only see encrypted packets heading to the VPN server. **TunnelVision**, published in May 2024 as
CVE-2024-3661, shows that this isn't guaranteed: whoever controls DHCP can make any traffic they like
leave in the clear, while the tunnel stays up and the icon stays green.

No encryption is broken. The packets simply never enter the tunnel. The problem therefore affects
[WireGuard]({{< relref "post/wireguard-vpn" >}}), OpenVPN and
[IPsec]({{< relref "post/ipsec-vs-wireguard" >}}) alike, whenever the routing table is what decides what
gets encrypted. HTTPS still protects the contents, but an eavesdropper sees the destinations, the
protocols and anything travelling without TLS.

## How it works

A "full tunnel" VPN does not replace the Wi-Fi's default route. It usually adds two more specific ones,
`0.0.0.0/1` and `128.0.0.0/1`, which together cover all of IPv4. That works because the kernel picks the
route with the longest prefix among those containing the destination $d$:

$$r^{*} = \arg\max_{r : d \in r} \text{len}(r)$$

But the same rule applies to anyone able to add routes, and DHCP can. **Option 121** (RFC 3442) hands the
client a list of static routes, and it is a legitimate feature used in corporate networks. Each route is
encoded as the prefix length, only the significant bytes of the destination, and the gateway:

$$\text{bytes}(p) = 1 + \lceil p/8 \rceil + 4$$

A `/2` takes 6 bytes. Four of them, 24 bytes, are enough to cover all of IPv4 and beat the VPN's two
`/1`s.

```mermaid
sequenceDiagram
    participant C as Client with VPN
    participant D as Hostile DHCP and gateway
    participant W as Site 203.0.113.10
    C->>D: DHCP Request
    D-->>C: ACK + option 121<br/>203.0.113.0/24 via 192.168.50.1
    Note over C: The /24 route beats<br/>the tunnel's /1
    C->>D: GET / in the clear
    D->>W: forwards (and reads)
    W-->>C: response
    Note over C,D: The tunnel stays up
```

The attacker may be the hotspot operator, or another client that answers before the legitimate server.
There is no need to wait for the next connection: with a short lease, the client soon asks again and can
receive new routes with the VPN already running.

## The attack

For the attacker it's one line of configuration. With `dnsmasq`, to be tried only in your own lab or with
authorization:

```bash {hl_lines=[4]}
dnsmasq --conf-file=/dev/null --port=0 --no-daemon \
  --interface=l0 --bind-interfaces \
  --dhcp-range=192.168.50.100,192.168.50.150,2m \
  --dhcp-option=121,0.0.0.0/0,192.168.50.1,203.0.113.0/24,192.168.50.1
```

The first route is the default one. It is needed because a client that receives option 121 must ignore
the Router option: without it the client would lose connectivity and the attack would be noticed. The
second is the bait.

I tested this with WireGuard in separate namespaces and a web server that replies with the address it is
contacted from ("ti vedo da" means "I see you from"). Before and after the new lease:

```console
# curl http://203.0.113.10/
ti vedo da 10.8.0.2              # inside the tunnel
# curl http://203.0.113.10/
ti vedo da 192.168.50.132        # outside, in the clear
# ip route get 203.0.113.10
203.0.113.10 via 192.168.50.1 dev c0 src 192.168.50.132 uid 0
```

Meanwhile the WireGuard handshake is recent and `wg show` reports nothing unusual. On the gateway,
`tcpdump` shows the HTTP request in readable form.

**`wg-quick` does not fix this by itself.** With `AllowedIPs = 0.0.0.0/0` it doesn't use the two `/1`s,
but a dedicated table and two rules:

```console {hl_lines=[2]}
0:      from all lookup local
32764:  from all lookup main suppress_prefixlength 0
32765:  not from all fwmark 0xca6c lookup 51820
32766:  from all lookup main
```

The highlighted line looks up the `main` table first, ignoring only the default route, so that the local
network stays reachable. The `/24` delivered by DHCP sits precisely in `main`, and wins. In the lab the
traffic left in the clear this way too.

## The defense

**1. A namespace for applications.** This is the most robust solution on Linux. The WireGuard interface is
created in the physical namespace, where its UDP socket stays, and is then moved to another one. In there
the Wi-Fi does not exist, and neither do the DHCP routes:

```bash {hl_lines=[2]}
ip netns add vpn
ip link set wg0 netns vpn            # wg0 already configured with keys and peer
ip -n vpn addr add 10.8.0.2/24 dev wg0
ip -n vpn link set lo up
ip -n vpn link set wg0 up
ip -n vpn route add default dev wg0
ip netns exec vpn curl http://203.0.113.10/     # ti vedo da 10.8.0.2
```

Only what is started inside the namespace is protected: the same `curl` run outside leaves in the clear.
Remember DNS too, with an `/etc/netns/vpn/resolv.conf` pointing at a resolver reachable through the
tunnel.

**2. Don't consult `main`.** If you don't need the local network, remove the rule that opens the gap:

```ini {hl_lines=[4]}
[Interface]
Address = 10.8.0.2/24
PrivateKey = ...
PostUp = ip rule del table main suppress_prefixlength 0
```

All traffic not marked by WireGuard now goes through table 51820, whatever `main` contains. The price is
losing printers and NAS boxes. Adding the local subnet back as an exception partly reopens the problem,
because DHCP chooses that too: better to allow the single address you need.

**3. A firewall that knows only one way out.** Routes say where to go, the firewall says where going is
forbidden. It's the [kill switch]({{< relref "post/opensase-kill-switch" >}}) principle, provided the rules
look at the interface and not merely at whether the tunnel is up:

```nft {hl_lines=[5,8]}
table inet vpnguard {
    chain output {
        type filter hook output priority filter; policy drop;
        oifname "lo" accept
        oifname "wg0" accept
        ip daddr 198.51.100.1 udp dport 51820 accept    # the VPN server
        udp sport 68 udp dport 67 accept                # DHCP
        counter reject
    }
}
```

The leak becomes a block: `curl` fails and the counter goes up. One side effect remains, pointed out by
the researchers. The attacker can divert one address at a time and watch whether the encrypted traffic
drops, inferring who you are talking to. That makes the firewall an excellent second line, but the
namespace is still preferable.

**4. Refuse routes from DHCP.** With systemd-networkd:

```ini {hl_lines=[2]}
[DHCPv4]
UseRoutes=false
UseGateway=true
```

The second line is needed because `UseGateway` follows the value of `UseRoutes`, and without a gateway
there is no browsing. With NetworkManager the equivalent setting is `ipv4.ignore-auto-routes yes`.
Networks that genuinely depend on option 121 will stop working.

Mind the difference between *refusing* and *not asking*. With `dhclient` I removed option 121 from the
`request` list: a normal server no longer sent it, but with `--dhcp-option-force` it arrived anyway and
the route was installed.

On networks you run yourself, [DHCP snooping]({{< relref "post/dhcp-snooping-dynamic-arp-inspection" >}})
blocks rogue servers. It does not help anyone joining a network whose owner is the attacker.

## Lab

You need two namespaces and no real VPN: to see which route wins, a fake interface called `wg0` is enough.
As root, in a virtual machine:

```bash
ip netns add client; ip netns add lan
ip link add c0 netns client type veth peer name l0 netns lan
ip link add wg0 netns client type veth peer name wg0p netns client
ip -n lan addr add 192.168.50.1/24 dev l0; ip -n lan link set l0 up
ip -n client addr add 192.168.50.100/24 dev c0
ip -n client addr add 10.8.0.2/24 dev wg0
for i in c0 wg0 wg0p; do ip -n client link set $i up; done
ip -n client route add default via 192.168.50.1
ip -n client route add 0.0.0.0/1 dev wg0
ip -n client route add 128.0.0.0/1 dev wg0
ip -n client route get 203.0.113.10          # dev wg0
```

1. Add by hand the route that would arrive from DHCP, `203.0.113.0/24 via 192.168.50.1`. What does
   `ip route get` say now?
2. Remove the `/24`. Which routes divert *all* traffic, without knowing the destinations? How many bytes do
   they take in option 121, including the default route?
3. Leave the attacker's routes in place and create table 51820 with a default via `wg0`. Which rule brings
   the traffic back into the tunnel?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li><code>via 192.168.50.1 dev c0</code>: the /24 is longer than the /1.</li>
<li>The four /2s: <code>0.0.0.0/2</code>, <code>64.0.0.0/2</code>, <code>128.0.0.0/2</code> and
<code>192.0.0.0/2</code>, all via <code>192.168.50.1</code>. That is 4 × 6 bytes, plus 5 for the default
(which has no destination bytes): 29 in total.</li>
<li><code>ip -n client route add default dev wg0 table 51820</code>, then
<code>ip -n client rule add not fwmark 51820 table 51820</code>. The new rule comes before
<code>main</code>, so the DHCP routes are no longer consulted. With a real VPN you must also mark the
encrypted packets (<code>wg set wg0 fwmark 51820</code>), otherwise the tunnel would try to run through
itself.</li>
</ol>
To clean up: <code>ip netns del client; ip netns del lan</code>.
</details>
{{< /rawhtml >}}

To check a suspicious network, look at the routes you received: `ip route show dev <interface>` should
show the local network, the default and little else. On the wire,
`tcpdump -nvi <interface> udp port 67 or udp port 68` decodes option 121 as `Classless-Static-Route`.

## Conclusion

TunnelVision uses a feature provided by the standard: DHCP can write to the routing table, and many VPNs
rely on exactly that table. "Connected" means the tunnel exists, not that traffic goes through it. For a
travelling laptop, a firewall tied to the interface is the minimum; where possible, a namespace removes
the problem at its root. The simplest check is still `ip route get` towards a public address: if it
doesn't answer with the VPN interface, someone has chosen another road.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
