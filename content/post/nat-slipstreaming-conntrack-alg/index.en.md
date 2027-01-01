---
title: "NAT slipstreaming: when the router's ALG opens the ports for you"
description: "An ALG (Application Layer Gateway) reads inside packets to help protocols like FTP and SIP open return ports. NAT slipstreaming abuses that courtesy: a web page convinces the conntrack helper to punch through the NAT toward an internal service. How the expectation works, why one well-crafted packet is enough, and the defense: turn off automatic helper assignment and bind helpers to the right ports only."
slug: "nat-slipstreaming-conntrack-alg"
date: 2027-01-01T09:00:00+02:00
lastmod: 2027-01-01T09:00:00+02:00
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
    - NAT slipstreaming
    - ALG
    - conntrack helper
    - nf_conntrack_helper
    - SIP ALG
    - nftables
math: true
toc: true
image: "cover-en.jpg"
links:
  - title: "RFC 959 — File Transfer Protocol"
    description: "The PORT command: FTP itself announces the data channel's address and port in cleartext. It is the model every ALG has to imitate."
    website: https://www.rfc-editor.org/rfc/rfc959
  - title: "RFC 3261 — SIP: Session Initiation Protocol"
    description: "SIP carries the media flow addresses inside the message body (SDP). The SIP ALG rewrites those fields and opens the matching pinholes."
    website: https://www.rfc-editor.org/rfc/rfc3261
  - title: "kernel.org — nf_conntrack sysctl"
    description: "nf_conntrack_helper: automatic helper assignment, disabled by default since kernel 4.7. It is the first switch of the defense."
    website: https://docs.kernel.org/networking/nf_conntrack-sysctl.html
  - title: "netfilter.org — Secure use of iptables and connection tracking helpers"
    description: "Netfilter's official note on why auto-assignment is dangerous and how to bind helpers to explicit ports."
    website: https://www.netfilter.org/documentation/HOWTO/netfilter-extensions-HOWTO-3.html
---

## Why it matters

A NAT is supposed to be a one-way street: the inside reaches the outside, the outside does not. Yet some
protocols break that rule out of necessity. Active-mode FTP, SIP, H.323, IRC DCC: they all negotiate a
**second connection** on a port chosen on the fly, and they announce it *inside* the payload. For that
return channel to cross the NAT, the router has to read inside the packets, work out which port it is
about to serve, and open a temporary gap toward the internal host. That piece of the router is called an
**ALG** — Application Layer Gateway — and on Linux it lives in the *conntrack helpers*.

NAT slipstreaming, made famous by Samy Kamkar in 2020, turns that courtesy around. A victim behind NAT
opens a hostile web page. The browser, with ordinary everyday HTTP traffic, is induced to emit a packet
that *looks* to the ALG like the announcement of an FTP or SIP data channel. The helper believes it,
registers the **expectation**, and opens a port from the outside toward an internal service that should
never have been reachable. No router exploit, no password: the attacker uses the NAT exactly as it was
designed to work. That is why it pays to understand the ALG before leaving it on.

## How it works

The key mechanism is the *expectation*: a reservation a helper deposits in conntrack saying "a related
flow is about to arrive on this tuple, let it through". The rule `ct state established,related accept` —
the same one from [stateful firewalls]({{< relref "post/stateful-firewalls-nftables" >}}) — accepts that
flow as `related`.

```mermaid
sequenceDiagram
    participant V as Victim (browser)
    participant R as Router / ALG helper
    participant A as Attacker
    A->>V: hostile web page (JS)
    Note over V: the JS forces a packet<br/>that imitates an FTP/SIP announcement
    V->>R: "PORT / SDP" packet toward the outside
    Note over R: the helper reads the payload,<br/>extracts IP:port, creates an EXPECTATION
    A->>R: inbound connection on the reserved port
    R->>V: conntrack marks the flow "related" → pinhole open
    Note over V,A: the attacker reaches an internal service
```

The cost of the attack is measured in how many tries it takes. If the return channel uses a port among
the ephemeral ones $P$ and the attacker can induce $k$ announcements, the probability of hitting at least
one useful port is

$$p = 1 - \left(1 - \frac{1}{P}\right)^{k}.$$

But slipstreaming does not guess: it is the helper itself that reads the port the attacker wrote into the
payload. The port is not random, it is **chosen**, so $k$ collapses to a handful of packets and $p$ tends
to 1. The real work of the attack is all in crafting a payload that survives how the browser splits it
into TCP segments and that the ALG recognizes as valid.

## The mechanism

The core is the helper doing exactly its job. Take active FTP: the client announces the data channel with
`PORT h1,h2,h3,h4,p1,p2` (RFC 959), where the six numbers are the IP and port in decimal. With an ALG on,
here is what shows up in the expectation table when that command passes:

```console {hl_lines=[6]}
# on the router, while an internal client does active FTP
# cat /proc/net/nf_conntrack_expect
297 l3proto = 2 proto = 6 src=0.0.0.0 dst=203.0.113.9 sport=0 dport=54210 ftp
#        ^ timeout   ^ tcp                ^ internal host       ^ port announced by PORT
# nft list ruleset | grep -A2 'ct helper'
	ct helper ftp-helper {
		type "ftp" protocol tcp
	}
```

That line is the pinhole: for 297 seconds, any connection toward `203.0.113.9:54210` will be treated as
`related` and pass the firewall. The helper created it by reading a number from the payload. Slipstreaming
consists of making the attacker write that number instead of the legitimate client — typically by inducing
the victim's browser to send, over a connection the ALG is inspecting, bytes that form a `PORT` (or an
`INVITE`/SDP for the SIP helper) with an IP and port of the attacker's choosing.

The takeaway is not the syntax of a payload, but the trust model: **an ALG believes what it reads in the
traffic and acts on the firewall accordingly.** If the traffic can be influenced by a remote page, the
firewall obeys that page.

## The defense

The good news: this class of attack closes at the root, and the closing is already the default on modern
kernels. Three layers, from the most general to the most specific.

**1. No automatic helper assignment.** Historically, Linux tried to attach a helper to *any* flow on the
protocol's "well-known" port (21 for FTP, 5060 for SIP). It is precisely this automatism that slipstreaming
exploits. Since kernel 4.7 the default is off; verify and pin it:

```ini {hl_lines=[2]}
# /etc/sysctl.d/10-conntrack.conf
net.netfilter.nf_conntrack_helper = 0
```

With this at `0`, no flow gets a helper just because it lands on the right port. If you do not run active
FTP, SIP or IRC through the router, **this alone is enough**: there are no ALGs, and switched off they
cannot open anything.

**2. If a helper is genuinely needed, bind it to an explicit port.** A legitimate internal SIP PBX needs
the helper. Then you assign it *by hand*, only to the traffic toward that server and that port, never
automatically. In nftables (tested with `nft -f` in a network namespace, ruleset that compiles clean):

```nft {hl_lines=[2,3,4,11]}
table inet filtro {
    ct helper sip-helper {
        type "sip" protocol udp
    }
    chain prerouting {
        type filter hook prerouting priority filter; policy accept;
        # ONLY toward the internal PBX, ONLY on the SIP port: nothing else gets the helper
        ip daddr 198.51.100.10 udp dport 5060 ct helper set "sip-helper"
    }
    chain forward {
        type filter hook forward priority filter; policy drop;
        ct state established,related accept
        ct state invalid drop
    }
}
```

The highlighted line is the only door into the ALG: a flow toward any other host, or on any other port,
is never inspected and so cannot generate an expectation. Slipstreaming needs the helper to look at the
browser's traffic (HTTP ports, arbitrary hosts): with the assignment bound to `198.51.100.10:5060`, that
traffic is never a candidate.

**3. Keep the helper's radius minimal.** An expectation created by an FTP helper should not be able to
open a gap toward a privileged port of the attacker's choosing: the announced port must be filtered. Here
nftables is needed again, because the `related` flow still passes through the `forward` chain, and there
it can be restricted:

```nft {hl_lines=[4]}
    chain forward {
        type filter hook forward priority filter; policy drop;
        # a "related" data channel is accepted only toward high ports, never toward 22/80/443…
        ct state related tcp dport >= 1024 accept
        ct state established accept
        ct state invalid drop
    }
```

The general rule: **a helper should serve one protocol, on one set of ports, toward one set of hosts, and
open only toward non-privileged ports.** Anything that widens that radius widens the slipstreaming surface.
It is the same principle as [microsegmentation]({{< relref "post/network-microsegmentation" >}}): the less
a component is allowed to do, the less it can be bent into doing the wrong thing.

## Lab

The goal of the lab is to *see* a helper create an expectation and then see it stay silent once it is bound
to an explicit port. Two namespaces, `client` and `gw`, with `gw` acting as router. As root, in a VM (no
real traffic toward third parties: everything stays between the namespaces):

```bash {hl_lines=[8,9]}
ip netns add client; ip netns add gw
ip link add c0 netns client type veth peer name g0 netns gw
ip -n client addr add 192.0.2.2/24 dev c0
ip -n gw addr add 192.0.2.1/24 dev g0
ip -n client link set c0 up; ip -n gw link set g0 up
ip -n client route add default via 192.0.2.1
ip netns exec gw sysctl -qw net.ipv4.ip_forward=1
# defense 1: automatic helper assignment OFF
ip netns exec gw sysctl -qw net.netfilter.nf_conntrack_helper=0
```

`gw` with an FTP helper bound **only** to port 21 toward a fake server `203.0.113.9`:

```bash
ip netns exec gw nft -f - <<'EOF'
table inet filtro {
    ct helper ftp-helper { type "ftp" protocol tcp; }
    chain prerouting {
        type filter hook prerouting priority filter; policy accept;
        ip daddr 203.0.113.9 tcp dport 21 ct helper set "ftp-helper"
    }
}
EOF
```

1. With `nf_conntrack_helper=0` and no `ct helper set` rule, let a fake `PORT` command pass toward any port
   (e.g. 8080) and watch `ip netns exec gw cat /proc/net/nf_conntrack_expect`. How many expectations show
   up?
2. Now send the same `PORT` toward `203.0.113.9:21` (the port bound to the helper). What changes in the
   expectation table?
3. Why does binding the helper to `ip daddr 203.0.113.9 tcp dport 21` make browser-driven slipstreaming
   ineffective, even though the FTP helper is loaded anyway?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li>None. With auto-assignment off and no explicit rule, the flow toward 8080 has no helper: the
<code>PORT</code> command is just bytes in a payload and creates no expectation. The table stays empty.</li>
<li>A line appears in <code>nf_conntrack_expect</code> with the tuple announced by the <code>PORT</code>:
the helper was attached to that flow (port 21 toward that host) and did its job, opening the pinhole. That
is the legitimate behavior of active FTP.</li>
<li>Because a browser's traffic goes to arbitrary hosts and ports (HTTP/HTTPS toward the attacker's site),
never toward <code>203.0.113.9:21</code>. The rule makes <em>only</em> that flow get the helper; the
browser's traffic is never inspected, so it cannot give birth to attacker-chosen expectations. The ALG
exists but is not reachable by the attack.</li>
</ol>
To clean up: <code>ip netns del client; ip netns del gw</code>.
</details>
{{< /rawhtml >}}

## Conclusion

NAT slipstreaming does not break a router: it convinces it to do its job on the attacker's behalf. The
weakness is not a bug in the ALG, it is the trust model — *I believe what I read in the payload and open
the firewall accordingly* — applied to traffic a remote page can influence. The defense follows the same
logic in reverse: do not let the helper look at traffic it should not. Turn off automatic assignment (it
is already the default, but verify it), and if you genuinely need a protocol, bind its helper to a precise
host and port. An ALG that inspects only the right flow has nothing to open by mistake. The rest of the
traffic, including the victim's browser, goes back to being what the NAT promised: a one-way street.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
