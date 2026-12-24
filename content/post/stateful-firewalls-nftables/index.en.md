---
title: "Stateful firewalls with nftables"
description: "From iptables to nftables: how conntrack follows the state of connections, and how to write a firewall that enforces the trust boundaries of your threat model with no return rules."
slug: "stateful-firewalls-nftables"
date: 2026-08-18T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Firewall
    - Linux
    - Hardening
keywords:
    - nftables
    - conntrack
    - stateful firewall
    - iptables nftables
image: "cover-en.jpg"
toc: true
math: false
links:
  - title: "nftables wiki"
    description: "The official documentation of the nftables project."
    website: https://wiki.nftables.org/
  - title: "netfilter conntrack"
    description: "The Linux kernel's connection tracking system."
    website: https://conntrack-tools.netfilter.org/
---

## Why it matters

The [threat model]({{< relref "post/threat-modeling-networks" >}}) produced rules such as "no
connections from the DMZ to the LAN" (T5) and "the guest network can't reach the LAN" (T1). A
firewall is the tool that puts them into practice. But a badly written firewall is worse than no
firewall: it gives a false sense of security. The difference between a fragile firewall and a solid
one comes down to one word: **state**.

On Linux the modern tool is **nftables**, which has been replacing iptables since 2014. Here we see
why state changes everything and how to write a readable ruleset.

## Stateless versus stateful

A **stateless** firewall judges every packet on its own, with no memory. To let the PC on the
LAN browse, it has to allow both the outbound packets to port 443 and the inbound ones from
port 443. But "allow inbound from 443" opens the door to anyone using that source port: an
attacker uses it to get in.

A **stateful** firewall remembers open connections. It allows the way out, and lets back in
**only** the replies that belong to a connection the host started. No return rule needed.
On Linux this memory is **conntrack**, and every connection goes through precise
states:

```mermaid
stateDiagram-v2
    [*] --> NEW: first packet (SYN)
    NEW --> ESTABLISHED: reply seen (SYN-ACK)
    ESTABLISHED --> ESTABLISHED: traffic both ways
    ESTABLISHED --> [*]: close / timeout
    NEW --> INVALID: packet that makes no sense
    note right of ESTABLISHED
        RELATED: a new connection tied
        to an existing one (e.g. FTP data, ICMP errors)
    end note
```

The golden rule of every stateful firewall fits on one line: **accept what is `established` or
`related`, drop what is `invalid`, and look carefully only at the `new` packets**.

## A commented nftables ruleset

This is the firewall of a host or a gateway. nftables uses a single file, with a syntax that is
more readable than iptables.

```nftables {hl_lines=[6,8,9,14]}
#!/usr/sbin/nft -f
flush ruleset

table inet filter {
    chain input {
        type filter hook input priority 0; policy drop;   # default: drop everything

        ct state established,related accept                 # replies on open connections
        ct state invalid drop                               # inconsistent packets: out right away
        iif lo accept                                       # loopback traffic is always fine

        ip protocol icmp icmp type echo-request limit rate 5/second accept
        icmpv6 type { nd-neighbor-solicit, nd-neighbor-advert, nd-router-advert, packet-too-big } accept   # without it IPv6 stops
        tcp dport 22 ct state new accept                    # SSH: new packets only
    }

    chain forward {
        type filter hook forward priority 0; policy drop;
        ct state established,related accept
        ct state invalid drop
        # the DMZ (10.0.1.0/24) must not reach the LAN (10.0.10.0/24) -> threat T5
        ip saddr 10.0.1.0/24 ip daddr 10.0.10.0/24 drop
        # the LAN can open connections to the outside and to the DMZ
        ip saddr 10.0.10.0/24 ct state new accept
    }

    chain output {
        type filter hook output priority 0; policy accept;
    }
}
```

The lines that matter:

- `policy drop` (line 6 and its twin in the forward chain): the default is **deny**. Everything that
  isn't explicitly allowed gets dropped. It is the opposite of "open up, then plug the holes".
- `ct state established,related accept` (line 8): this is the line that makes the firewall stateful.
  Replies pass with no return rules.
- `ct state invalid drop` (line 9): drops packets that don't belong to any valid
  connection, such as certain scans.
- `tcp dport 22 ct state new accept` (line 14): SSH is allowed only as a **new** connection.
  Note that no rule is needed to let the replies back: line 8 already handles them.

You load and inspect it like this:

```bash
nft -f firewall.nft        # load the ruleset
nft list ruleset           # show it
conntrack -L               # list tracked connections in real time
```

## The attack that state stops

A classic `nmap -sA` scan (ACK scan) sends ACK packets with no underlying connection, to
work out which ports are filtered. On a badly written stateless firewall that accepts ACKs
"because they look like replies", the scan maps the network. On the one above, a lone ACK doesn't
find an `established` connection and the `drop` policy throws it away. There is one exception: by default Linux
(`net.netfilter.nf_conntrack_tcp_loose=1`) treats that ACK as `new`, not `invalid`, so that it can
pick up connections already in progress. On port 22, where `new` is allowed, the packet therefore gets through and
the scan receives a RST. With `sysctl -w net.netfilter.nf_conntrack_tcp_loose=0` it becomes `invalid` and
is dropped there too.

```bash
# from the attacker node, against the gateway: the scan must reveal nothing
nmap -sA 10.0.0.1
```

## nftables versus iptables

| | iptables | nftables |
|---|---|---|
| Tables | separate for IPv4/IPv6 (`iptables`/`ip6tables`) | a single one (`inet`) for both |
| Syntax | one rule per line, verbose | sets, maps, compact syntax |
| Multiple conditions | multiple rules | a single rule with `set` and `map` |
| Project status | maintenance mode | official successor |

There is no reason to write new firewalls in iptables in 2026. If you have existing iptables
rulesets you can convert them with `iptables-translate`.

## Lab

In the containerlab lab, on the `gateway` node:

1. Load the ruleset with `nft -f firewall.nft` and check `nft list ruleset`.
2. From `victim`, open an outbound connection (`curl` to a service on the gateway) and look at
   `conntrack -L` on the gateway: the connection shows up as `ESTABLISHED`.
3. From `attacker`, try `nmap -sA 10.0.0.1` and then `nmap -sS 10.0.0.1`.
4. Repeat `-sA` with `nf_conntrack_tcp_loose=0` and watch which packets increase the `invalid` counter (`nft list ruleset` shows the
   counters if you add `counter` to the rules).

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> why does the output chain have policy accept and not drop?</summary>
<p>It's a choice, not a requirement. On a single host, filtering output too is safer (it limits
what a compromised process can contact), but it makes the ruleset much longer and risks
breaking legitimate services. For a teaching firewall you start with output in accept and filter only
input and forward. In a high-security environment you put output in <code>policy drop</code> too
and list the allowed destinations: it's the same Zero Trust principle as in the
<a href="/p/zero-trust-architecture/">dedicated post</a>, applied to outbound traffic.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A solid firewall rests on three choices: default `drop`, state with conntrack, and rules that
say _only_ what is new and allowed. State removes whole categories of mistakes (the return
rules) and with them whole categories of attacks.

The firewall blocks what it recognises as forbidden. But what happens when the traffic is allowed and
still carries an attack? You need something that looks _inside_ the packets. That is the job of an
IDS/IPS.

**Next in the series:** [05 · IDS/IPS with Suricata]({{< relref "post/ids-ips-suricata" >}}) ·
[Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
