---
title: "Zeek and Network Security Monitoring: from packets to logs that tell the story of the attack"
description: "An IDS looks for signatures, Zeek describes what happened. How the event engine works, which logs it produces (conn.log, dns.log, ssl.log), how to write a script to detect C2 beaconing and how to feed the SIEM."
slug: "zeek-network-security-monitoring"
date: 2026-10-15T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - IDS/IPS
    - Packet Analysis
    - Linux
keywords:
    - Zeek
    - Network Security Monitoring
    - NSM
    - beaconing
    - C2
    - conn.log
    - threat hunting
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "Zeek Documentation"
    description: "Official documentation: installation, logs, scripting language and frameworks."
    website: https://docs.zeek.org/en/master/
  - title: "Zeek — Notice Framework"
    description: "The framework to generate, filter and forward alerts from scripts."
    website: https://docs.zeek.org/en/master/frameworks/notice.html
  - title: "Zeek Package Manager"
    description: "The catalogue of community packages (zkg), including JA3, beaconing and protocol detectors."
    website: https://packages.zeek.org/
  - title: "RFC 7011 — IPFIX Protocol Specification"
    description: "The standard for exporting flow records, the 'poor cousin' of metadata-based NSM."
    website: https://www.rfc-editor.org/rfc/rfc7011
---

## Why it matters

With [Suricata]({{< relref "post/ids-ips-suricata" >}}) you answer the question "does this packet
match a known signature?". It's a useful but limited question: a C2 with a new domain, valid TLS and
low-volume traffic has no signatures. What gives it away is **behaviour**: connections at regular
intervals, a client talking to a single host every 60 seconds for days, a self-signed certificate on
an unusual port.

**Zeek** (formerly Bro) was built for this: it isn't a signature engine but a *traffic analyser* that turns
packets into structured logs and programmable events. It's the foundation of **Network Security Monitoring (NSM)**:
always collect network metadata, so that when an indicator shows up (an IP, a hash, a domain) you can
reconstruct after the fact who talked to whom. Zeek is complementary to the
[SIEM]({{< relref "post/siem-log-correlation" >}}): it produces the network log that the SIEM correlates with the host logs.

## How it works

Zeek reads from an interface (or from a pcap), reassembles flows and parses protocols in
an **event engine**. Everything recognised generates an event (`connection_state_remove`, `dns_request`,
`ssl_established`); the scripts in the *policy layer* react to events and write to the **Logging framework**
or raise a `Notice`.

```mermaid
flowchart LR
    P[Packets / pcap] --> E[Event engine<br/>reassembly + parsing]
    E -->|events| S[Zeek scripts<br/>policy layer]
    S --> L[TSV/JSON logs<br/>conn dns http ssl files]
    S --> N[Notice framework<br/>alerts]
    L --> SIEM[(SIEM / data lake)]
    N --> SIEM
```

Every connection has a **uid** that ties it to all the other logs: from a line in `conn.log` you jump to the
`dns.log` that resolved the name and to the `ssl.log` with the certificate. It's this, more than the individual fields,
that makes Zeek an investigation tool.

| Log | Content | Why you need it |
|---|---|---|
| `conn.log` | Every L3/L4 flow: IPs, ports, duration, bytes, `conn_state` | Baseline, beaconing, exfiltration |
| `dns.log` | Queries, answers, rcode | DGA, [DNS tunneling]({{< relref "post/dns-tunneling-detection" >}}) |
| `ssl.log` | SNI, TLS version, cert chain | Odd certs, [ECH]({{< relref "post/encrypted-client-hello" >}}) |
| `http.log` | Method, host, URI, user-agent | Downloaders, suspicious user-agents |
| `files.log` | Hashes (MD5/SHA1) of files in transit | Known malware, retroactive IOCs |

## The attack

A typical C2 implant does **beaconing**: at fixed intervals it queries the server for commands. To avoid being
trivial it adds *jitter*, a random delay. Let's simulate a 60 s beacon with 10% jitter:

```bash
# simulate an HTTPS beacon to a lab host, every 60s ±10%
while true; do
  curl -sk https://c2.lab.example/ping -o /dev/null
  sleep $(awk 'BEGIN{srand(); print 60 + (rand()-0.5)*12}')
done
```

A human analyst doesn't notice it in the sea of traffic; a byte count doesn't either (there are few). But the
intervals are too regular to be human traffic. We measure regularity with the
**coefficient of variation** of the intervals $\Delta t_i$ between successive connections of the same
source-destination pair:

$$
CV = \frac{\sigma(\Delta t)}{\mu(\Delta t)}
$$

For human browsing $CV$ is high (> 1: bursts and pauses); for a beacon with 10% jitter it's about
$0{,}06$. A threshold like $CV < 0{,}2$ with at least 20 samples isolates candidates with few false positives
(legitimate timers remain: NTP, update checkers, monitoring, to be put on an allowlist).

## The defence

First the deployment: Zeek in JSON mode, on the switch's mirror port (see
[packet analysis]({{< relref "post/packet-analysis-wireshark" >}})) or on a TAP.

```bash
zeekctl deploy                                   # start the standalone cluster
zeek -C -r sospetto.pcap LogAscii::use_json=T    # offline analysis of a pcap
zeek-cut -d ts id.orig_h id.resp_h id.resp_p < conn.log | head
```

Then the script. For every orig/resp pair we keep the latest timestamps and, on each new connection, compute
the $CV$ of the intervals:

```zeek {hl_lines=[3,12,19,24]}
@load base/frameworks/notice

module Beacon;

export {
    redef enum Notice::Type += { Beacon::Suspect };
    const min_samples = 20 &redef;
    const max_cv = 0.2 &redef;
}

global last_seen: table[addr, addr] of time &create_expire=6hrs;
global gaps: table[addr, addr] of vector of double &create_expire=6hrs;

event connection_state_remove(c: connection)
    {
    local o = c$id$orig_h;
    local r = c$id$resp_h;
    local now = c$start_time;

    if ( [o, r] in last_seen )
        {
        if ( [o, r] !in gaps ) gaps[o, r] = vector();
        gaps[o, r] += time_to_double(now) - time_to_double(last_seen[o, r]);

        if ( |gaps[o, r]| >= min_samples )
            {
            local mu = 0.0; local var = 0.0;
            for ( i in gaps[o, r] ) mu += gaps[o, r][i];
            mu /= |gaps[o, r]|;
            for ( i in gaps[o, r] ) var += (gaps[o, r][i] - mu) * (gaps[o, r][i] - mu);
            var /= |gaps[o, r]|;
            if ( mu > 0.0 && sqrt(var) / mu < max_cv )
                {
                NOTICE([$note=Beacon::Suspect, $conn=c,
                        $msg=fmt("Intervalli regolari %s -> %s (media %.1fs)", o, r, mu),
                        $identifier=cat(o, r), $suppress_for=6hrs]);
                delete gaps[o, r];
                }
            }
        }
    last_seen[o, r] = now;
    }
```

The highlighted lines are the ones that matter: the table with `&create_expire` (memory is limited, without
expiry the state would grow forever), the $CV$ computation, the `NOTICE` and the suppression of duplicate
alerts with `$suppress_for`. Load it from `local.zeek` with `@load ./beacon` and forward `notice.log` to the
SIEM. Zeek already has mature packages for this (installed with `zkg`): in production it's better to start from
those and use the script as a learning base.

Three operational tips:

- **Size the hardware to the traffic**: above ~1 Gbit/s you need a cluster with several workers and per-flow
  load balancing (AF_PACKET).
- **Encryption**: the TLS payload is opaque, but `conn.log`, `ssl.log` and timing stay visible; that's why
  beaconing shows up even over HTTPS.
- **Retention**: metadata is cheap. Keeping 90 days of `conn.log` is worth more than 3 days of full pcap.

## Lab

Download a pcap with beacon traffic (or generate your own with the `curl` script above, capturing with
`tcpdump -i br0 -w beacon.pcap`) and answer:

1. Which command extracts from `conn.log` the pairs with more than 20 connections to the same host?
2. Why does 50% jitter make it harder to detect the beacon with a fixed threshold on $CV$?
3. How do you tell a beacon from a legitimate update checker?

{{< rawhtml >}}
<details><summary>Solution</summary>

<p><strong>1.</strong> Aggregation with <code>zeek-cut</code> and <code>sort</code>:</p>
<pre><code>zeek-cut id.orig_h id.resp_h &lt; conn.log | sort | uniq -c | sort -rn | awk '$1 &gt; 20'</code></pre>

<p><strong>2.</strong> With uniform ±50% jitter the intervals vary between 0.5μ and 1.5μ, so
<code>CV</code> ≈ 0.29: above the 0.2 threshold. You fix it by raising the threshold (more false positives) or
by using more robust metrics, such as the median and the median absolute deviation, or a test on the
dominant period (autocorrelation).</p>

<p><strong>3.</strong> From context: destination (reputation, domain age, certificate in
<code>ssl.log</code>), user-agent in <code>http.log</code>, amount of data transferred and, above all,
whether a known process on the host justifies the traffic. Legitimate update checkers go on the allowlist.</p>

</details>
{{< /rawhtml >}}

## Conclusion

Signatures tell you *what* is known; metadata tells you *what happened*. Zeek gives you a queryable network
memory: when an IOC surfaces weeks later, you can ask who contacted that IP and when. Beaconing with $CV$
is just one example of behavioural detection, but it shows the method: pick an invariant the attacker
struggles to hide and measure it. Pair it with [Suricata]({{< relref "post/ids-ips-suricata" >}})
for signatures and with the [SIEM]({{< relref "post/siem-log-correlation" >}}) for correlation.

**Next in the series:** [Port knocking and SPA]({{< relref "post/port-knocking-spa" >}}) · [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
