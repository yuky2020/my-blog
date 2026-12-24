---
title: "DNS RPZ and sinkholing: blocking threats at resolution time"
description: "DNS is the first step of almost every attack: blocking it there is cheap. How Response Policy Zones work, how to write RPZ rules in BIND and Unbound, what you can do with a sinkhole and what the limits are (DoH, literal IPs, DNSSEC)."
slug: "dns-rpz-sinkholing"
date: 2026-12-02T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - DNS Security
    - Hardening
    - Linux
keywords:
    - RPZ
    - Response Policy Zone
    - DNS sinkhole
    - BIND
    - Unbound
    - threat intelligence
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "BIND 9 ARM — Response Policy Zone (RPZ) Rewriting"
    description: "Official BIND documentation on RPZ format and actions."
    website: https://bind9.readthedocs.io/en/latest/reference.html#response-policy-zone-rpz-rewriting
  - title: "Unbound — RPZ"
    description: "NLnet Labs documentation on RPZ support in the Unbound resolver."
    website: https://unbound.docs.nlnetlabs.nl/en/latest/topics/filtering/rpz.html
  - title: "RFC 8914 — Extended DNS Errors"
    description: "How a resolver can explain to the client why an answer was blocked or filtered."
    website: https://www.rfc-editor.org/rfc/rfc8914
  - title: "RFC 2308 — Negative Caching of DNS Queries"
    description: "The caching behaviour of NXDOMAIN/NODATA answers, relevant to how blocks propagate."
    website: https://www.rfc-editor.org/rfc/rfc2308
---

## Why it matters

Almost every attack goes through a DNS lookup: malware has to find its C2, phishing lives on a domain, exfiltration over HTTPS needs a name. If the resolver refuses to answer, the connection **never even starts**. It's the cheapest control point on the network: no inline appliance, no TLS inspection, a single service to run.

**Response Policy Zones (RPZ)** are the de facto standard mechanism for this: a special DNS zone, distributable via AXFR/IXFR like a normal zone, that tells the resolver *which answers to rewrite*. This article complements [DNS tunneling]({{< relref "post/dns-tunneling-detection" >}}) (detecting abuse) and [DNSSEC and DoH]({{< relref "post/dns-security-dnssec-doh" >}}) (authenticating answers): here we see how to **enforce a policy**.

## How it works

Before returning an answer to the client, the recursive resolver checks it against the rules of the configured RPZs. If a rule matches, the answer is replaced.

```mermaid
sequenceDiagram
    participant C as Client
    participant R as Resolver (RPZ)
    participant Z as RPZ zone
    participant A as Authoritative DNS
    C->>R: A? evil.example
    R->>Z: match on evil.example?
    Z-->>R: yes → action "NXDOMAIN"
    R-->>C: NXDOMAIN (the query never leaves)
    C->>R: A? www.example.org
    R->>Z: match?
    Z-->>R: no rule
    R->>A: normal resolution
    A-->>R: 203.0.113.10
    R-->>C: 203.0.113.10
```

Rules are ordinary records, where the **record name** is the trigger and the **RDATA** is the action:

| Trigger (owner name) | What it catches |
|---|---|
| `evil.example` | the requested name (QNAME) |
| `*.evil.example` | all subdomains |
| `32.2.0.0.192.rpz-ip` | the IP *present in the answer* (`192.0.0.2/32`) |
| `ns.evil.example.rpz-nsdname` | the domain's authoritative nameservers |

| Action (RDATA) | Effect |
|---|---|
| `CNAME .` | answers `NXDOMAIN` |
| `CNAME *.` | answers `NODATA` (name exists, no records) |
| `CNAME rpz-passthru.` | exception: let it through (whitelist) |
| `A 192.0.2.53` | **sinkhole**: answers with an IP you control |

The **sinkhole** is the most interesting action for the defender: instead of blocking silently, you redirect the client to a server of yours, which records *who* tried to contact the malicious domain. A host asking for `evil.example` is a host to analyse.

A new block does not propagate instantly. With the zone transferred at intervals and the resolver cache, in the worst case:

$$T_{\max} = T_{\text{refresh}} + \text{TTL}_{\text{cache}}$$

With `NOTIFY`+IXFR the first term drops to a few seconds; the second shrinks with a low `max-cache-ttl` (or by remembering that answers already cached *before* the rule stay valid until they expire, see [RFC 2308](https://www.rfc-editor.org/rfc/rfc2308)).

## The attack

A compromised host contacts its C2 using a generated (DGA) or fixed name. With no policy, the resolver resolves everything:

```bash
$ dig +short c2.evil.example @10.0.0.53
198.51.100.77
$ curl -sk https://c2.evil.example/beacon
```

The attacker knows the limits of RPZ too, and tries to get around them:

```bash
# 1. Literal IP: no DNS query
curl -sk https://198.51.100.77/beacon

# 2. DoH to a public resolver: your resolver sees nothing
curl -s -H 'accept: application/dns-json' \
  'https://dns.example-doh.net/dns-query?name=c2.evil.example&type=A'

# 3. New name (DGA): not on any blocklist yet
dig +short x7k2q9.evil-new.example
```

This defines what an RPZ can and cannot do: it blocks **known names** that go through your resolver. The other cases need complementary controls (below).

## The defence

### BIND 9

```bash
# /etc/bind/named.conf.options
options {
    recursion yes;
    allow-recursion { 10.0.0.0/8; };
    response-policy { zone "rpz.local"; } break-dnssec no qname-wait-recurse no;
};

# /etc/bind/named.conf.local
zone "rpz.local" {
    type primary;
    file "/etc/bind/db.rpz.local";
    allow-query { none; };
    allow-transfer { none; };
};
```

```dns {hl_lines=[5,6,7,8]}
; /etc/bind/db.rpz.local
$TTL 60
@   IN SOA localhost. root.localhost. ( 2026120201 3600 600 86400 60 )
    IN NS  localhost.
c2.evil.example        CNAME .                 ; NXDOMAIN
*.evil-new.example     CNAME *.                ; NODATA on the whole domain
phish.example          A     192.0.2.53        ; sinkhole
safe.evil.example      CNAME rpz-passthru.     ; exception
```

Lines 5–8 are the actual rules. `break-dnssec no` means that for clients that validate DNSSEC the rewrite is **not** applied (the rewritten answer would fail validation): it's a deliberate choice, discussed below.

### Unbound

```yaml {hl_lines=[2,5,6,7]}
server:
    module-config: "respip validator iterator"

rpz:
    name: "rpz.local"
    zonefile: "/etc/unbound/rpz.local.zone"
    rpz-log: yes
    rpz-log-name: "rpz-local"
```

`rpz-action-override: nxdomain` exists, but it should not go here: it would force `NXDOMAIN` on every rule, wiping out sinkhole and exceptions. `respip` goes **before** `validator` in `module-config`, otherwise the rules are not evaluated. `rpz-log: yes` writes one line for every block: that's the signal to send to the [SIEM]({{< relref "post/siem-log-correlation" >}}).

### Closing the escape routes

```bash
# nftables: clients can use ONLY the corporate resolver (no external DoH/DoT)
table inet dnsonly {
  chain forward {
    type filter hook forward priority 0; policy accept;
    ip saddr 10.0.0.0/8 ip daddr != 10.0.0.53 udp dport 53 reject
    ip saddr 10.0.0.0/8 ip daddr != 10.0.0.53 tcp dport { 53, 853 } reject
  }
}
```

For DoH on 443 you also need to block known DoH resolvers (at IP/SNI level) or an explicit proxy, as in [Egress filtering]({{< relref "post/egress-filtering-data-exfiltration" >}}). For names not yet listed, the answer is **detection** (NXDOMAIN rate, name entropy), mentioned in the post on DNS tunneling.

### Which feed?

RPZs are fed by threat intelligence feeds (public or commercial) via zone transfer. Practical rules:

- start in **log-only mode** and measure false positives before blocking;
- keep a **whitelist** zone (`rpz-passthru`) with higher priority than the blocklists;
- low TTL on the RPZ zone (60 s) so you can remove a false positive quickly.

## Lab

1. With Unbound or BIND in a namespace, add the rule `c2.evil.example CNAME .` and check with `dig` the change from a normal answer to `NXDOMAIN`.
2. Change the action to sinkhole (`A 192.0.2.53`) and start `python3 -m http.server 80` on that IP: what information do you get about who connects?
3. From a client, run `curl --resolve c2.evil.example:443:198.51.100.77 https://c2.evil.example/`: does the RPZ block it? Why?
4. Compute $T_{\max}$ if `refresh` is 3600 s, `NOTIFY` is disabled and the cached TTL is 300 s.

{{< rawhtml >}}
<details><summary>Solution</summary>

<p><b>1.</b> Before: <code>NOERROR</code> with an A record. After (and after <code>rndc reload</code> / <code>unbound-control reload</code>): <code>status: NXDOMAIN</code>. Check the <code>rpz-log</code> log too.</p>

<p><b>2.</b> You see the client's source IP, the <code>Host</code> header, path and User-Agent: enough to identify the infected host and the type of malware. With HTTPS you only see SNI and IP, unless you terminate TLS with a certificate the client would not trust enough to accept.</p>

<p><b>3.</b> No: <code>--resolve</code> skips DNS entirely, so the resolver never sees the query. Same case as the literal IP: the RPZ only controls what goes through the resolver. You need an egress firewall or the <code>rpz-ip</code> trigger (which only fires if the IP appears in an <i>answer</i>).</p>

<p><b>4.</b> $T_{\max}=3600+300=3900$ s ≈ 65 minutes. With <code>NOTIFY</code>+IXFR it drops to a few seconds + 300 s.</p>

</details>
{{< /rawhtml >}}

## Conclusion

RPZs turn the resolver into an enforcement point: a few zone lines block or redirect known names before a single connection starts, and the logs show which hosts are trying to reach them. They are not a complete solution: they don't see literal IPs, outbound DoH or freshly generated names. They work well as a **cheap first layer**, combined with egress filtering, a single allowed resolver and detection on DNS traffic.

**Next in the series:** more deep dives coming soon · [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
