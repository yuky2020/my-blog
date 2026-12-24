---
title: "Firewall with nftables"
description: "nftables is Linux's modern firewall, the successor to iptables: a single syntax for IPv4/IPv6, tables, chains and sets. The principle is always default drop: deny everything, open only what's needed. A complete, commented ruleset for a typical server, with stateful tracking, loopback protection and SSH rate limiting."
slug: "firewall-nftables"
date: 2026-03-24T09:00:00+01:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - nftables
    - Firewall
keywords:
    - nftables
    - firewall linux
    - default drop
    - stateful firewall
image: "cover-en.jpg"
toc: true
links:
  - title: "nftables wiki"
    description: "Official documentation of the nftables syntax and examples."
    website: https://wiki.nftables.org/
  - title: "man 8 nft"
    description: "The command to manage the nftables ruleset."
    website: https://www.netfilter.org/projects/nftables/manpage.html
---

## Why it matters

The [chapter on services]({{< relref "post/systemd-servizi-e-unit" >}}) reduced what runs; the
firewall decides what, of what runs, is *reachable from the network*. It is the second safety net: if
by mistake a service keeps listening on all interfaces, a **default drop** firewall
still protects it. **nftables** is the modern framework (it replaces iptables): a single syntax for
IPv4 and IPv6, more readable, with tables, chains and sets.

## The principle: default drop

The default policy of an input chain must be **drop**: everything blocked, you open only the
necessary exceptions. The opposite (default accept plus block some things) always leaves holes for what you
forgot.

```mermaid
flowchart LR
    P[Incoming packet] --> E{Matches an<br/>accept rule?}
    E -->|yes| A[ACCEPT]
    E -->|no| D[DROP<br/>default policy]
    style D fill:#fde2e4,stroke:#e63946
```

## A complete ruleset

The file lives in `/etc/nftables.conf`. This is a solid starting point for a server:

```text {hl_lines=[9,12,18,23]}
#!/usr/sbin/nft -f
flush ruleset

table inet filter {
    set ssh4 { type ipv4_addr; flags dynamic; timeout 5m; }   # one counter per IP
    set ssh6 { type ipv6_addr; flags dynamic; timeout 5m; }
    chain input {
        type filter hook input priority 0;
        policy drop;                          # DEFAULT DROP: everything denied except exceptions

        iif "lo" accept                       # loopback traffic always ok
        ct state established,related accept   # replies to connections we started
        ct state invalid drop                 # malformed/out-of-state packets

        meta l4proto { icmp, ipv6-icmp } accept   # ping and errors; ICMPv6 is indispensable

        # SSH: more than 4 new connections per minute FROM THE SAME IP gets dropped
        tcp dport 22 ct state new update @ssh4 { ip saddr limit rate over 4/minute } drop
        tcp dport 22 ct state new update @ssh6 { ip6 saddr limit rate over 4/minute } drop
        tcp dport 22 accept

        # public services
        tcp dport { 80, 443 } accept
    }
    chain forward { type filter hook forward priority 0; policy drop; }
    chain output  { type filter hook output  priority 0; policy accept; }
}
```

Key points: `ct state established,related accept` is what makes the firewall **stateful**: you don't have to
open ports for the *replies* to traffic you start. The `ssh4` and `ssh6` sets keep
a counter **for each address** and slow down brute force. Watch out for the short version that circulates, `limit rate
4/minute accept` on its own: that limit is **global**, and a bot only has to use it up to lock you out. `policy drop` on the forward chain stops the machine from forwarding traffic unless you
explicitly ask for it.

## Applying it and making it persistent

```bash
nft -c -f /etc/nftables.conf      # -c = check: validates WITHOUT applying
systemctl enable --now nftables   # applies at boot and now
nft list ruleset                  # shows the active ruleset
```

If the machine runs **Docker**, two warnings: `flush ruleset` also deletes its rules, which only come back when you
restart it, and ports published with `-p` go through the forward chain, not input. To keep them local, publish them on
`127.0.0.1:8080:80`.

As with SSH, **don't lock yourself out**: if you administer remotely, make sure the SSH rule is
there *before* applying a default drop, and keep a session open.

## Sets and source restrictions

**Sets** make rules compact and maintainable, for example to open SSH only from trusted networks:

```text {hl_lines=[2,3,6]}
table inet filter {
    set admin_nets { type ipv4_addr; flags interval;
                     elements = { 10.0.0.0/8, 192.168.1.0/24 } }
    chain input {
        # ... (loopback, established as above) ...
        ip saddr @admin_nets tcp dport 22 accept   # SSH ONLY from admin networks
    }
}
```

Restricting SSH to the administration networks only is stronger than any rate limit: the public Internet
can't even reach the port.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I've already reduced the listening services and hardened SSH, isn't the firewall redundant? Why block what isn't reachable anyway because the service isn't there?</summary>
<p>It is redundant in the good sense of the word: it is <em>defence in depth</em>, meaning protection that counts
precisely when the other layers fail, and that is why it should not be skipped. Reducing services and
hardening SSH shrinks the surface, but it depends on you having done it <em>correctly and for
ever</em>, on a system that changes. Think of what the firewall covers that the other layers don't. First,
mistakes and drift: tomorrow you install a package that starts a service listening on
<code>0.0.0.0</code> without you noticing, or a colleague does, or an update re-enables
something. With default drop, that service stays unreachable from outside until you open the port
explicitly: the firewall turns "exposed by mistake" into "blocked anyway". Second, wrong
binding: a service you thought was bound to localhost might listen on all interfaces because of a
default or a configuration error; the firewall is the last barrier. Third, restriction by
source, which services can't do on their own: with sets you can say "SSH only from admin networks", something
SSH itself does not filter at network level, and this makes the public Internet unable even to
reach the port, let alone brute force it. Fourth, stateful tracking and dropping invalid packets
protect from malformed traffic regardless of services. The principle is that each layer assumes the
others can fail: if you rely only on reducing services, one mistake once is enough to stay
exposed; with a default drop firewall, that mistake is covered. It costs one configuration
file and pays off every time something else goes wrong, which on a living system is a
matter of when, not if.</p>
</details>
{{< /rawhtml >}}

## Conclusion

nftables in default drop, stateful, with rate limits on SSH and source restrictions via sets, is the
network barrier that also protects against the mistakes of the other layers. The firewall and the reduction of
services work together on the same goal: the network surface. Let's look at it systematically
(what listens, where, and how to narrow it) in the [next chapter]({{< relref
"post/superficie-di-rete-servizi" >}}).
