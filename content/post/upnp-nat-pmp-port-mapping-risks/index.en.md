---
title: "UPnP and NAT-PMP: ports opened from the LAN without asking anyone"
description: "How UPnP IGD, NAT-PMP and PCP create port mappings on the router automatically, how a compromised host abuses them to expose services or pivot, and how to disable or limit them with miniupnpd and nftables, with lab and solution."
slug: "upnp-nat-pmp-port-mapping-risks"
date: 2026-12-21T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Firewall
    - Attacks
    - Hardening
    - Linux
keywords:
    - UPnP
    - NAT-PMP
    - PCP
    - port mapping
    - SSDP
    - miniupnpd
    - CallStranger
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 6886 — NAT Port Mapping Protocol (NAT-PMP)"
    description: "Apple's protocol for asking the gateway for a port mapping, over UDP 5351."
    website: https://www.rfc-editor.org/rfc/rfc6886
  - title: "RFC 6887 — Port Control Protocol (PCP)"
    description: "The successor to NAT-PMP, with optional authentication and support for firewalls and IPv6."
    website: https://www.rfc-editor.org/rfc/rfc6887
  - title: "RFC 6970 — UPnP IGD–PCP Interworking Function"
    description: "How UPnP Internet Gateway Device maps onto PCP, useful for understanding its model."
    website: https://www.rfc-editor.org/rfc/rfc6970
  - title: "NVD — CVE-2020-12695 (CallStranger)"
    description: "Vulnerability in UPnP SUBSCRIBE that allows SSRF, bypass of controls and exfiltration."
    website: https://nvd.nist.gov/vuln/detail/CVE-2020-12695
---

## Why it matters

NAT is often mistaken for a firewall: "behind NAT nobody gets in". That is true only as long as nobody inside asks to open a port. **UPnP IGD**, **NAT-PMP** (RFC 6886) and **PCP** (RFC 6887) exist precisely for this: they let any host on the LAN tell the router "forward WAN port 2222 to me". No authentication, no user confirmation. Malware on a PC, a camera or a game console can therefore **punch through the perimeter from the inside**, and the edge firewall sees nothing unusual: the router itself created the rule.

It is the opposite of the [default-deny outbound and inbound]({{< relref "post/firewall-nftables" >}}) principle: network policy is delegated to the least trustworthy devices. It also helps to understand why [segmentation]({{< relref "post/network-microsegmentation" >}}) cannot depend on what the gateway grants "for convenience".

## How it works

UPnP IGD uses three ingredients: **SSDP** for discovery (multicast `239.255.255.250`, UDP 1900), an XML description of the device over HTTP and **SOAP** actions such as `AddPortMapping`. NAT-PMP and PCP are simpler: a UDP packet to port 5351 on the default gateway.

```mermaid
sequenceDiagram
    participant H as LAN host (compromised)
    participant R as Router (miniupnpd)
    participant I as Internet
    H->>R: M-SEARCH (SSDP, UDP 1900)
    R->>H: 200 OK, LOCATION: XML description
    H->>R: SOAP AddPortMapping (WAN 2222 -> 192.168.1.50:22)
    R->>R: DNAT + FORWARD rule
    R->>H: OK response
    I->>R: TCP to WAN:2222
    R->>H: forward to 192.168.1.50:22
```

Every mapping has a **lease** (duration): if the client does not renew, the rule expires. Many devices ask for infinite leases (`0`), and the rules survive until the router reboots. The overall risk grows quickly with the number of devices: if each of the $n$ hosts has probability $p$ of being compromised or misconfigured, the probability that *at least one* opens a port is

$$P = 1 - (1-p)^n$$

With $p = 2\%$ and $n = 40$ devices (a home with IoT) you get $P \approx 55\%$: it is not a rare event, it is the norm.

## The attack

With `miniupnpc` you can do everything from any host. First you discover the gateway and list its state, then you create the mapping:

```bash
# discovery and existing mappings
upnpc -l

# expose SSH of an internal host to the Internet, infinite lease
upnpc -a 192.168.1.50 22 2222 TCP 0

# check from outside (another machine, router WAN IP)
nmap -Pn -p 2222 203.0.113.7

# the same via NAT-PMP: mapping request to the gateway
natpmpc -a 2222 22 tcp 3600
```

With malware the typical scenario is opening a **C2 channel or inbound reverse shell** that the perimeter does not see as such; it pairs well with [pivoting via SSH]({{< relref "post/ssh-tunneling-pivoting" >}}). There is also a second problem: **implementation bugs**. *CallStranger* (CVE-2020-12695) exploits the `CALLBACK` header of UPnP `SUBSCRIBE`: the device makes HTTP requests to a URL chosen by the attacker, hence SSRF, LAN scanning and exfiltration. With `nmap` you can see how a device responds:

```bash
nmap -sU -p 1900 --script upnp-info 192.168.1.0/24
```

## The defence

The basic rule: **UPnP/NAT-PMP off** on the gateway, and static, documented mappings where needed. If a use case requires them (gaming, video conferencing), limit them with `miniupnpd` so that only authorised hosts can request only certain ports:

```ini {hl_lines=[2,8,9]}
# /etc/miniupnpd/miniupnpd.conf
secure_mode=yes          # a host can only map towards itself
enable_natpmp=no
enable_upnp=yes
ext_ifname=eth0
listening_ip=192.168.1.1/24
port=5000                # fixed HTTP port, so the firewall can filter it
allow 40000-40100 192.168.1.20/32 40000-40100
deny  0-65535 0.0.0.0/0 0-65535
```

Then the firewall: on VLANs that must never map anything (IoT, guests, servers) drop SSDP and NAT-PMP/PCP towards the router, and avoid default forwarding from the LAN to the outside without an explicit rule.

```bash {hl_lines=[4,5]}
table inet filter {
  chain input {
    type filter hook input priority 0; policy drop;
    iifname { "vlan-iot", "vlan-guest" } udp dport { 1900, 5351 } counter drop
    iifname { "vlan-iot", "vlan-guest" } ip daddr 239.255.255.250 counter drop
    ct state established,related accept
    iifname "vlan-lan" udp dport 1900 accept
    iifname "vlan-lan" tcp dport 5000 accept   # miniupnpd SOAP
  }
}
```

Other countermeasures: monitor the list of mappings (`upnpc -l` or the `nft list ruleset` table) with a periodic check that flags differences from a baseline, an [IDS]({{< relref "post/ids-ips-suricata" >}}) that alerts on SSDP and SOAP `AddPortMapping`, and on the WAN side a periodic port scan to verify that the perimeter matches the inventory. For devices that cannot be patched the cleanest choice is to isolate them in a VLAN with no access to the gateway for these protocols.

## Lab

In an isolated lab set up a Linux router with `miniupnpd` (with and without `secure_mode` and `deny`), a "client" VM and an "Internet" VM.

1. From the client run `upnpc -a <IP-client> 22 2222 TCP 0` and check from "Internet" that the port answers. Which rule did the router create?
2. With the `deny 0-65535 ...` configuration repeat the request: what changes?
3. A compromised host with IP `192.168.1.77` tries to map the port towards `192.168.1.50`. With `secure_mode=yes` does it work?
4. What is the probability that at least one host out of 60 is compromised if $p = 1\%$?

{{< rawhtml >}}
<details><summary>Solution</summary>
<p><strong>1.</strong> The router added a DNAT rule in PREROUTING (WAN:2222 → 192.168.1.50:22) and an accept rule in the forward chain managed by <code>miniupnpd</code>. You can see them with <code>nft list ruleset</code> or <code>iptables -t nat -S</code>.</p>
<p><strong>2.</strong> The request is rejected (SOAP error 718/"ConflictInMappingEntry" or 606 "Action not authorized", depending on the version) and no rule is created: the <code>deny</code> lines close everything that is not explicitly allowed.</p>
<p><strong>3.</strong> No. With <code>secure_mode=yes</code> the daemon accepts only mappings towards the source IP of the request: host 192.168.1.77 cannot expose another host. Mappings towards itself are still possible.</p>
<p><strong>4.</strong> $P = 1-(0.99)^{60} \approx 45\%$.</p>
</details>
{{< /rawhtml >}}

## Conclusion

UPnP and NAT-PMP were born to make applications work without configuration, but they move control of the perimeter from the administrator to the least trusted device on the network. The defences are simple and should be applied in order: turn them off by default, limit them by host and port where needed, filter SSDP and 5351 between segments, and periodically check from outside what is really reachable. NAT is not a firewall; it becomes one only with rules written by whoever is responsible for the network.

**Next in the series:** [SIP and VoIP security]({{< relref "post/sip-voip-security-srtp" >}}) · [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
