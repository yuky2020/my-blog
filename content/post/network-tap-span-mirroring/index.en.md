---
title: "Network TAP, SPAN and port mirroring: giving eyes to IDS and NSM"
description: "How to get traffic to a sensor: TAP, SPAN, mirroring with tc on Linux, oversubscription and blind spots, and how to protect the monitoring port from sniffing and evasion."
slug: "network-tap-span-mirroring"
date: 2026-11-25T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - IDS/IPS
    - Packet Analysis
    - Hardening
keywords:
    - network TAP
    - SPAN
    - port mirroring
    - tc mirred
    - oversubscription
    - Suricata
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "tc-mirred(8) — Linux manual page"
    description: "The tc action that copies or redirects packets to another interface, the basis of mirroring on Linux."
    website: https://man7.org/linux/man-pages/man8/tc-mirred.8.html
  - title: "Suricata — documentazione ufficiale"
    description: "Configuring af-packet, capture and tuning of IDS/NSM sensors."
    website: https://docs.suricata.io/en/latest/
  - title: "RFC 7011 — IPFIX Protocol Specification"
    description: "Exporting flow records, a low-bandwidth alternative to full capture."
    website: https://www.rfc-editor.org/rfc/rfc7011
  - title: "MITRE ATT&CK — T1040 Network Sniffing"
    description: "The traffic interception technique, relevant to poorly protected mirror ports."
    website: https://attack.mitre.org/techniques/T1040/
---

## Why it matters

An IDS or an NSM system such as [Zeek]({{< relref "post/zeek-network-security-monitoring" >}}) or [Suricata]({{< relref "post/ids-ips-suricata" >}}) only sees what reaches it. If the sensor is wired badly, detection is an illusion: no alert doesn't mean no attack, it may mean no packet. The **visibility** problem comes before the rules.

There are two sides. The first is defensive: getting a faithful copy of the traffic to the sensor without disturbing production. The second is offensive: the mirror port is a point where *all* traffic is duplicated, so whoever controls or saturates it gets interception or blindness. This article ties in with [packet analysis with Wireshark]({{< relref "post/packet-analysis-wireshark" >}}) and [MACsec]({{< relref "post/macsec-layer2-encryption" >}}), which shows what changes when the link is encrypted.

## How it works

There are three ways to get a copy of the traffic:

- **TAP** (Test Access Point): a passive device inline on the cable, copper or fibre, that duplicates both directions onto two monitoring ports. It doesn't drop packets by design and has no address.
- **SPAN** (or port mirroring): the switch copies the traffic of one or more source ports to a destination port. It's cheap, but the copy has low priority and can drop frames.
- **Software mirroring** (`tc mirred`, bridge, eBPF) on a Linux host or hypervisor, useful in labs and in the cloud.

```mermaid
flowchart LR
    C[Client] --- SW[Switch]
    SW --- S[Server]
    SW -. SPAN copy .-> M[Monitoring port]
    M --> IDS[Suricata / Zeek sensor]
    T{{Inline TAP}} -. duplicates Rx/Tx .-> IDS
```

The physical limit is **oversubscription**. If $n$ source ports at speed $r_i$ in full duplex are copied to a destination port of capacity $C$, the mirrored traffic is $2\sum_i r_i u_i$ (with $u_i$ the average utilisation) and the fraction lost at steady state is

$$L = \max\!\left(0,\; 1-\frac{C}{2\sum_{i=1}^{n} r_i\,u_i}\right)$$

With four 1 Gbit/s ports at 40% utilisation the mirror is worth $2\cdot 4\cdot 0{,}4 = 3{,}2$ Gbit/s on a 1 Gbit/s destination: $L \approx 69\%$. The sensor sees less than a third of the traffic, and it loses it precisely during the peaks, when it's needed most.

## The attack

Two scenarios. The first is **evasion by saturation**: the attacker generates useless traffic (even between two hosts they control) to fill the mirror and make the frames of the real attack drop, which the switch discards without warning.

```bash
# two attacker hosts on the same mirrored VLAN: UDP flood that eats SPAN bandwidth
iperf3 -c 10.0.1.50 -u -b 900M -t 120 -P 2
```

The second is **sniffing on the monitoring port**: if the sensor's interface has an IP, answers ARP and has open services, a compromised host on the management segment can reach a machine that *sees all traffic in cleartext*, including credentials from unencrypted protocols.

```bash
# compromised or misconfigured sensor side: everything goes through here
tcpdump -ni mon0 -A 'tcp port 21 or tcp port 110 or tcp port 23' | grep -i -E 'user|pass'
```

Finally, the classic configuration mistakes: SPAN forgotten on a production port, a mirrored VLAN that includes sensitive data with no legal basis, `tcp-segmentation-offload` enabled so the sensor sees super-packets that never existed on the wire.

## The defence

On the switch you limit the mirror to what you need and put the destination in a dead VLAN:

```text {hl_lines=[1,2]}
monitor session 1 source interface Gi0/1 - 2 both
monitor session 1 destination interface Gi0/24
!
interface Gi0/24
 description SENSORE-IDS no-ip
 switchport mode access
 switchport access vlan 999
 spanning-tree bpdufilter enable
 no shutdown
```

On Linux (hypervisor, lab, software sensor), mirroring with `tc` and hardening the capture interface:

```bash {hl_lines=[2,3,9,10,11]}
# copy eth1 ingress and egress to mon0
tc qdisc add dev eth1 handle ffff: ingress
tc filter add dev eth1 parent ffff: matchall action mirred egress mirror dev mon0
tc qdisc add dev eth1 handle 1: root prio
tc filter add dev eth1 parent 1: matchall action mirred egress mirror dev mon0

# the capture port: no IP, no ARP, no offload that alters frames
ip addr flush dev mon0
ip link set mon0 arp off promisc on up
ethtool -K mon0 gro off lro off tso off gso off rx off
sysctl -w net.ipv6.conf.mon0.disable_ipv6=1
```

On the sensor, Suricata captures with `af-packet` and reports loss metrics, which should be monitored like a service:

```yaml {hl_lines=[3,4]}
af-packet:
  - interface: mon0
    cluster-id: 99
    cluster-type: cluster_flow
    defrag: yes
```

After startup, `suricatasc -c "dump-counters"` and the `capture.kernel_drops` counters tell you how many packets the kernel lost: above 1%, detection is already degraded. When bandwidth isn't enough you move to a **packet broker** that filters and balances, or you give up full capture in favour of IPFIX flow records (RFC 7011), much lighter. If the link is encrypted with MACsec, the TAP only sees ciphertext: the capture point has to move downstream of decryption, or onto the endpoint.

## Lab

With two namespaces and a Linux bridge (`br0`), connect `h1` and `h2`, add `mon0` as a third port without an IP and mirror `br0`-`h1`.

1. Generate `h1 → h2` traffic and check with `tcpdump -ni mon0` that the copy is complete.
2. Limit `mon0` to 100 Mbit/s (`tc qdisc add dev mon0 root tbf rate 100mbit burst 32k latency 50ms`) and run `iperf3 -b 300M`: how much reaches the sensor?
3. What is the theoretical fraction lost, and how does it compare with what you measured?

{{< rawhtml >}}
<details><summary>Solution</summary>
<p>1. With the <code>matchall action mirred egress mirror dev mon0</code> filter both ingress and egress show up on <code>mon0</code>; if you see only one direction, check that you installed both qdiscs.</p>
<p>2. The 300 Mbit/s flow is mirrored at 300 Mbit/s (only one useful direction) onto 100 Mbit/s: about a third gets through, the rest is dropped by the <code>tbf</code>, as the switch would do.</p>
<p>3. $L = 1 - 100/300 \approx 0{,}67$; the measurement (<code>tc -s qdisc show dev mon0</code>, <em>dropped</em> counter) should give you a close value, with a gap due to bursts and header overhead.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A sensor is worth as much as the copy of traffic it receives. Choose a TAP when fidelity is critical, SPAN when cost matters and you measure the losses, and always treat the monitoring port as a sensitive asset: no IP, isolated VLAN, offloads off, drop counters under alert. Without this, Suricata rules are of little use.

**Next in the series:** more deep dives on detection and visibility · [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
