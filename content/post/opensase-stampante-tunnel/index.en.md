---
title: "The printer two metres away that the VPN can't see"
description: "The kill switch blocks the home network too. Leaving it outside the tunnel means subtracting one network from another, without disconnecting the office."
slug: "opensase-stampante-tunnel"
date: 2026-12-23T20:07:00+01:00
lastmod: 2026-12-23T20:07:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - VPN
    - Routing
    - Python
keywords:
    - "split tunneling"
    - "rete locale VPN"
    - "CIDR"
    - "kill switch"
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0054"
    description: "Local networks outside the tunnel."
    website: https://yuky2020.github.io/opensase/adr/0054-local-networks-outside-the-tunnel/
---

## The problem: the printer has vanished

You connect to the company network from home. Traffic is protected, internal apps work. You send a document to
print and nothing happens. The printer is two metres away.

It's a direct consequence of the [kill switch]({{< relref "post/opensase-kill-switch" >}}). With the tunnel up,
nothing must go out any other way. And the printer, to the computer, is "another way".

The only solution was to turn off the kill switch, that is, give up all protection for a sheet of paper.

## The easy solution, and why it breaks something else

It's natural to say: let's leave private addresses outside the tunnel. Those starting with `10.`, `192.168.`
and their relatives are reserved for local networks.

But "private" doesn't mean "nearby". Company networks use the same addresses too. If a site lives in
`10.30.0.0/24`, the rule would send it outside the tunnel, where nobody answers. We'd have fixed the printer
and broken the server.

## Subtracting one network from another

What's needed is a difference: **the private networks, minus the company's**. The resulting set stays outside,
everything else inside.

```mermaid
flowchart LR
    P["ico:portatile Laptop"] --> D{"Private and<br/>not the company's?"}
    D -- "yes" --> S["ico:documento Printer<br/>192.168.1.50"]
    D -- "no" --> T["ico:lucchetto Tunnel"]
    T --> A["ico:server Site<br/>10.30.0.7"]
    T --> I(("Internet"))
    style T fill:#fde2e4,stroke:#e63946
```

With ranges it would be quick. But routing tables don't talk about ranges, they talk about **prefixes**: blocks
whose size is a power of two. Removing a small block from a big one means covering what's left with other blocks.

The algorithm is like cutting a cake to isolate one slice. You halve it. The half without the slice is kept
whole, the other is halved again. Removing a `/24` from a `/8` takes 16 cuts, hence 16 prefixes.

All Clients use the same code for this calculation. Two implementations getting a boundary wrong in different
ways would be a nightmare to diagnose.

## The painful cases

- **Your network is the same as the company's.** Your home uses `10.30.0.0/24`, just like the site. The network
  you're physically connected to wins: you reach your home, not the site.
- **Android wants the opposite.** Up to Android 12 you can't say "everything except". You have to list what
  *goes into* the tunnel, so the complement is computed.
- **Rules change while you're connected.** Removing the old ones and adding the new ones would leave an exposed
  instant. During the change, a second copy of the block stays active.
- **Port 53 stays closed.** Even towards the local network. Otherwise the home router would see the names of
  every site you visit.

## What it doesn't cover

- **Local traffic isn't checked.** It doesn't pass through the Edge, so no filters and no log. A hotel network
  is a "local network" too. Anyone who can't accept that can enforce a full tunnel with `enforceFullTunnel`.
- **Names.** `stampante.lan` doesn't work yet, only the address. That's a separate problem.

## Lab

The difference between networks with Python's standard library. Save it as `reti.py`:

```python
from ipaddress import collapse_addresses, ip_address, ip_network


def sottrai(base, togli):
    """Le reti di base, senza gli indirizzi di togli."""
    reti = [ip_network(b) for b in base]
    for t in map(ip_network, togli):
        nuove = []
        for r in reti:
            if t.supernet_of(r):
                continue  # entirely inside: it disappears
            if r.supernet_of(t):
                nuove += r.address_exclude(t)  # split around the hole
            else:
                nuove.append(r)
        reti = nuove
    return sorted(collapse_addresses(reti))


LOCALI = ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"]
AZIENDA = ["10.30.0.0/24"]  # a site, reachable only from the tunnel

fuori = sottrai(LOCALI, AZIENDA)
print(len(fuori), "reti fuori dal tunnel. Quelle attorno al buco:")
for r in fuori:
    if r.prefixlen > 21:
        print("  ", r)


def strada(ip):
    dentro = any(ip_address(ip) in r for r in fuori)
    return "rete locale" if dentro else "tunnel"


for ip, cosa in [("192.168.1.50", "stampante"), ("10.30.0.7", "server in sede"),
                 ("10.30.1.7", "NAS di casa"), ("192.0.2.10", "Internet")]:
    print(f"{ip:14} {cosa:15} -> {strada(ip)}")

android = sottrai(["0.0.0.0/0"], [str(r) for r in fuori])
print("rotte da dare ad Android:", len(android))
```

Run it with `python3 reti.py`:

```text
18 reti fuori dal tunnel. Quelle attorno al buco:
   10.30.1.0/24
   10.30.2.0/23
   10.30.4.0/22
192.168.1.50   stampante       -> rete locale
10.30.0.7      server in sede  -> tunnel
10.30.1.7      NAS di casa     -> rete locale
192.0.2.10     Internet        -> tunnel
rotte da dare ad Android: 32
```

Look at the two addresses starting with `10.30`. The
first belongs to the site and goes into the tunnel, the second is at home and stays out. Only one number changes.

The final 32 routes say the same thing from Android's point of view: the whole Internet, minus your kitchen,
plus the office.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Why not let the user choose?</summary>
<p>Because the user is also the person a bad actor would try to talk into it: "to watch the video, disable the
protection". Here the administrator decides the list, it arrives signed, and the portal warns if someone puts a
public network in it.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A protection that stops you from working gets switched off. Allowing the printer, with a well-computed boundary,
protects more than an absolute ban that everyone works around.

The printer now answers at its address. But nobody remembers `192.168.1.50`. In the [next chapter]({{< relref "post/opensase-nomi-locali" >}}) we try to make
it answer to its name, without telling the router everything else.

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
