---
title: "Two offices with the very same network"
description: "Milan and Turin both use 192.168.1.0/24. Instead of renumbering an office, OpenSASE gives it a nickname."
slug: "opensase-sedi-stessa-rete"
date: 2026-12-23T20:11:00+01:00
lastmod: 2026-12-23T20:11:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - NAT
    - Routing
    - Python
keywords:
    - "NETMAP"
    - "reti sovrapposte"
    - "192.168.1.0/24"
    - "site to site"
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0051"
    description: "Address mapping for sites."
    website: https://yuky2020.github.io/opensase/adr/0051-site-address-mapping/
---

## The problem: everyone lives at number 192.168.1

Milan and Turin have to be connected to the same company network. The technician asks for the addresses.
Milan: `192.168.1.0/24`. Turin: `192.168.1.0/24`.

It's not bad luck. It's the factory default of a great many routers, and nobody changes it until they have to.

Now, if someone writes to `192.168.1.50`, where does the packet go? The network can't guess. In the first
version, in fact, the Control Plane rejected the second site: two identical routes can't coexist.

## The textbook answer

The correct answer is: change the addresses of one of the two. That means touching printers, cameras,
servers, the management software with an address written inside it by someone who no longer works there. In a
small office it's a weekend. In twenty branches it's a project.

## A nickname for every site

The alternative is to leave the offices alone and change **how the rest of the network sees them**. Milan
stays `192.168.1.x` for the people who work there, but from outside it's called `10.201.1.x`. Turin from outside
is `10.201.2.x`.

```mermaid
flowchart LR
    U["ico:portatile Remote"] -- "10.201.1.50" --> E["ico:server Edge"]
    U -- "10.201.2.50" --> E
    E --> M["ico:router Milan<br/>10.201.1.x = 192.168.1.x"]
    E --> T["ico:router Turin<br/>10.201.2.x = 192.168.1.x"]
    M --> A["ico:server 192.168.1.50"]
    T --> B["ico:server 192.168.1.50"]
    style E fill:#fde2e4,stroke:#e63946
```

The translation happens on the site's Connector, the last point before the office. The Edge and the Clients
know nothing: they see different addresses, as if the problem had never existed.

## It's not home NAT

The home router translates **many into one**: everyone goes out with the same address. From outside you can't
choose whom to talk to.

Here the translation is **one to one**. The first part of the address, the network part, changes. The last part
stays: Milan's `.50` is `.50` from outside too. The two networks must be the same size, so every address has
exactly one twin, in both directions.

In Linux the mechanism already exists and is called `NETMAP`. The real work was something else.

## Two places that must say the same thing

The map is written in two places: in the Control Plane, which distributes the routes, and in the Connector,
which translates. If they don't match, traffic for Milan's accounting can end up at some random address.

So when a Connector announces itself as active for a site, it **declares its own map**. If it differs from the
registered one, the Control Plane refuses. Better a disconnected site with a clear error than a site connected
to the wrong network.

## What it doesn't cover

- **Addresses written inside messages.** Some protocols, such as SIP telephony or old active FTP, write their
  own address into the content. Translation changes the envelope, not the letter: whoever reads it finds
  `192.168.1.50` and doesn't know which site it belongs to.
- **Human confusion.** The same printer has two addresses, depending on where you look from. The portal shows
  both, but it's better to use names.
- **The address of whoever arrives.** The site's computers see remote colleagues with their tunnel address.

## Lab

Two identical sites and a translation in a few lines. Save it as `sedi.py`:

```python
from ipaddress import ip_address, ip_network


class Sede:
    def __init__(self, nome, vera, mappata):
        self.nome = nome
        self.vera, self.mappata = ip_network(vera), ip_network(mappata)
        if self.vera.prefixlen != self.mappata.prefixlen:
            raise ValueError("le due reti devono avere la stessa dimensione")

    def _sposta(self, ip, da, a):
        """Cambia la rete e conserva la parte dell'host."""
        return a[int(ip_address(ip)) - int(da.network_address)]

    def entra(self, dest):
        return self._sposta(dest, self.mappata, self.vera)

    def esce(self, sorgente):
        return self._sposta(sorgente, self.vera, self.mappata)


sedi = [Sede("Milano", "192.168.1.0/24", "10.201.1.0/24"),
        Sede("Torino", "192.168.1.0/24", "10.201.2.0/24")]

for dest in ("10.201.1.50", "10.201.2.50"):
    sede = next(s for s in sedi if ip_address(dest) in s.mappata)
    vero = sede.entra(dest)
    print(f"{dest} -> {sede.nome}, {vero} | risposta da {sede.esce(vero)}")

ok = all(s.esce(s.entra(ip)) == ip for s in sedi for ip in s.mappata)
print("andata e ritorno per tutti i 512 indirizzi:", ok)

try:
    Sede("Roma", "192.168.0.0/23", "10.201.3.0/24")
except ValueError as e:
    print("Roma:", e)
```

Run it with `python3 sedi.py`:

```text
10.201.1.50 -> Milano, 192.168.1.50 | risposta da 10.201.1.50
10.201.2.50 -> Torino, 192.168.1.50 | risposta da 10.201.2.50
andata e ritorno per tutti i 512 indirizzi: True
Roma: le due reti devono avere la stessa dimensione
```

The same `192.168.1.50` appears twice
and there's no ambiguity, because the site has already been chosen before translating. And the last line shows
why the networks must be equally big: five hundred offices don't fit into two hundred and fifty doors.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Couldn't the site name have been added to every packet?</summary>
<p>That's the alternative that was evaluated and rejected: a separate routing table for every organisation. It
would have required changes to every path inside the Edge. And it wouldn't have solved this case, because Milan
and Turin belong to the <em>same</em> organisation.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Some problems aren't solved by convincing everyone to do the right thing. They're solved by putting a translator
where it's needed, and making sure it translates using everyone's dictionary.

The site is now connected, with a single box. The day the box breaks, the office is cut off. The [next chapter]({{< relref "post/opensase-due-scatole" >}})
puts in two, and finds out that two can quarrel.

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
