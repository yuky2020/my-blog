---
title: "The Cyber Kill Chain applied to networking: where to intercept an attack"
description: "The seven stages of the Lockheed Martin Cyber Kill Chain mapped to real network controls: what a firewall, IDS, or DNS resolver sees at each stage, and why breaking the chain just once is enough to stop the attack."
slug: "cyber-kill-chain-network-defense"
date: 2026-12-07T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Threat Modeling
    - IDS/IPS
    - Hardening
keywords:
    - cyber kill chain
    - lockheed martin
    - mitre att&ck
    - network defense
    - threat modeling
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "Lockheed Martin - Cyber Kill Chain"
    description: "Original document defining the seven-stage intrusion analysis model."
    website: https://www.lockheedmartin.com/en-us/capabilities/cyber/cyber-kill-chain.html
  - title: "MITRE ATT&CK"
    description: "Matrix of real-world observed tactics and techniques, complementary to the kill chain and used for mapping controls."
    website: https://attack.mitre.org/
  - title: "NIST SP 800-61 Rev. 2 - Computer Security Incident Handling Guide"
    description: "NIST guide to the incident response lifecycle, reference for the detection and containment phases mentioned in this article."
    website: https://csrc.nist.gov/pubs/sp/800/61/r2/final
  - title: "MITRE - Zeek and Suricata in the ATT&CK framework"
    description: "Official mapping of ATT&CK techniques to network data sources, useful for linking the kill chain to telemetry."
    website: https://attack.mitre.org/resources/
---

## Why it matters

A network attack is not a single event: it is a **sequence** of steps, each of which has to succeed
for the next one to make sense. If the attacker cannot get the payload to execute, the exploit does
nothing. If they cannot maintain access, executing a payload once is not enough. That observation,
formalized by Lockheed Martin in 2011 as the **Cyber Kill Chain**, changes the defense problem: you
do not need to block *everything* the attacker does, you just need to break the chain at **any one
point**.

For anyone designing network controls (firewalls, [IDS/IPS]({{< relref "post/ids-ips-suricata" >}}),
[DNS security]({{< relref "post/dns-security-dnssec-doh" >}}),
[NSM]({{< relref "post/zeek-network-security-monitoring" >}})), the kill chain is a practical lens:
for each stage, what does the network infrastructure actually see, and what can it do to interrupt
it?

## How it works

The original model separates seven stages, from reconnaissance to the final objective:

```mermaid
flowchart LR
    R["1 Reconnaissance"] --> W["2 Weaponization"]
    W --> D["3 Delivery"]
    D --> E["4 Exploitation"]
    E --> I["5 Installation"]
    I --> C2["6 Command & Control"]
    C2 --> A["7 Actions on Objectives"]

    classDef net fill:#1f6feb,color:#fff,stroke:none
    class R,D,C2,A net
```

The stages highlighted in blue (**Reconnaissance**, **Delivery**, **Command & Control**, **Actions on
Objectives**) are the ones where activity *crosses the network* and leaves an observable trace for a
network control. The others (Weaponization, Exploitation, Installation) happen mostly on the host or
while preparing the artifact, and fall under [Linux hardening]({{< relref "post/kernel-hardening-sysctl" >}})
and EDR rather than this article.

A useful formal point: if the probability that a single control misses a stage is $p$, and the stages
were independent, the probability that an attack passes through $n$ monitored stages unscathed is

$$P(\text{successo completo}) = \prod_{i=1}^{n} p_i$$

Even with mediocre controls ($p_i = 0{,}3$ across each of the four network stages), the combined
probability drops to $0{,}3^4 = 0{,}0081$: less than 1%. That is the case for **defense in depth**
along the chain, instead of relying on a single perfect control in one spot, which does not exist in
practice.

## The attack: what the network observes at each stage

Without running anything, here is what an attacker typically puts on the wire, stage by stage:

**1. Reconnaissance.** Blanket DNS queries, port scans ([Nmap]({{< relref "post/port-scanning-nmap-detection" >}})),
HTTP requests to nonexistent endpoints, and certificate transparency log lookups to enumerate
subdomains. Noise before contact.

**3. Delivery.** The malicious attachment or link arrives over SMTP or HTTP. This is where
[SPF/DKIM/DMARC]({{< relref "post/email-authentication-spf-dkim-dmarc" >}}) and attachment filtering
at the mail gateway matter.

**6. Command & Control.** Once the implant is installed, traffic to the C2 server has recognizable
patterns: regular intervals (*beaconing*), algorithmically generated domains (DGA), unusual
User-Agent strings, or tunneling inside DNS ([DNS tunneling]({{< relref "post/dns-tunneling-detection" >}}))
or legitimate TLS.

**7. Actions on Objectives.** Data exfiltration to external storage, lateral movement over SMB/RDP,
or a second stage being downloaded. This is where
[egress filtering]({{< relref "post/egress-filtering-data-exfiltration" >}}) gets the final word.

An example Suricata rule for C2 beaconing (overly regular intervals are the tell; see also
[NetFlow/IPFIX]({{< relref "post/netflow-ipfix-flow-analysis" >}}) for flow analysis):

```
alert tls any any -> $EXTERNAL_NET any (msg:"Possible C2 beacon - low jitter interval";
    flow:established,to_server;
    flowbits:set,conn.tls_established;
    threshold: type both, track by_src, count 20, seconds 600;
    classtype:trojan-activity; sid:9000011; rev:1;)
```

This is not a definitive detector (real beaconing is better identified by measuring the coefficient
of variation of intervals, as in the chapter on [Zeek and NSM]({{< relref "post/zeek-network-security-monitoring" >}})),
but it illustrates the idea: every stage has a network signature, even a rough one, that you can
build a rule around.

## The defense: one control per stage

The table below maps each network stage to a control already covered in the series, along with the
directive that enables it:

| Stage | Network control | Reference |
|---|---|---|
| Reconnaissance | Rate limiting on DNS queries/scans, [RPZ sinkholing]({{< relref "post/dns-rpz-sinkholing" >}}) | `nftables` meter + `dnsdist` |
| Delivery | SPF/DKIM/DMARC enforcement, [WAF]({{< relref "post/web-application-firewall-owasp-crs" >}}) | `p=reject` in DMARC |
| Command & Control | Default-deny egress, [DNS tunneling detection]({{< relref "post/dns-tunneling-detection" >}}), [TLS inspection]({{< relref "post/tls-inspection-forward-proxy" >}}) | explicit proxy + SNI allowlist |
| Actions on Objectives | [Egress filtering]({{< relref "post/egress-filtering-data-exfiltration" >}}), DLP, segmentation | `nftables` + IPFIX |

The configuration that moves the needle most is often the simplest one: **default-deny egress**. A
C2 implant that cannot reach its external server is dead in the water, no matter what exploit it used
to get there.

```nftables {hl_lines=[7,8]}
table inet filter {
    set allowlist_egress { type ipv4_addr; elements = { 198.51.100.20 } }
    set dns_resolver_aziendale { type ipv4_addr; elements = { 10.0.0.53 } }

    chain egress {
        type filter hook output priority filter; policy drop;
        tcp dport { 80, 443 } ip daddr @allowlist_egress accept
        udp dport 53 ip daddr @dns_resolver_aziendale accept
        ct state established,related accept
        oif "lo" accept
        log prefix "EGRESS-DENY: " drop
    }
}
```

The highlighted lines are the point: outbound traffic only passes to allowlisted destinations (or
resolvers), not to "any host on 443", which is the exact channel modern C2 uses to blend into
legitimate HTTPS traffic.

## Lab

Given this Zeek log excerpt (`conn.log`, simplified fields), identify the most likely kill chain
stage for each line and the control that would have caught it.

```
1  10.0.5.21 -> 198.51.100.7:443   duration=0.4s  bytes=1200    ogni 60s esatti, 40 connessioni
2  10.0.5.21 -> 8.8.8.8:53         query_type=TXT  payload=180B  (dominio: a9f3e1.data.evil.example)
3  10.0.5.21 -> 203.0.113.50:445   bytes=15MB      destinazione: file server interno diverso dal solito
```

{{< rawhtml >}}
<details><summary>Solution</summary>

<p><strong>Line 1.</strong> A fixed 60s interval across 40 connections is the classic signature of <strong>C2 beaconing</strong> (stage 6). A coefficient of variation near zero on the intervals confirms it statistically. Control: a low-jitter threshold rule, or blocking the destination if it is not on the egress allowlist.</p>
<p><strong>Line 2.</strong> A DNS TXT query with a high-entropy domain and an unusually large payload for a plain lookup is <strong>DNS tunneling</strong>, typically used for C2 (stage 6) or exfiltration (stage 7) when HTTPS is blocked. Control: a resolver that blocks anomalous TXT/NULL queries and an RPZ rule on the domain.</p>
<p><strong>Line 3.</strong> 15 MB to an unusual internal file server over SMB is consistent with <strong>lateral movement</strong> inside the <strong>Actions on Objectives</strong> stage (or staging for exfiltration). Control: segmentation (the client should not have direct SMB access to that server) and alerts on anomalous per-host volume.</p>

</details>
{{< /rawhtml >}}

## Conclusion

The Cyber Kill Chain does not predict which exploit an attacker will use, and it does not need to: it
tells you where to look. Every stage that touches the network (reconnaissance, delivery, C2,
exfiltration) leaves a signal observable by controls you probably already have (DNS, firewall, IDS,
NetFlow). Breaking the chain at a single point is enough to stop the attack. The job of defense in
depth is making sure there is more than one point where that can happen.

[Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
