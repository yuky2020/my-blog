---
title: "Asking the router only for the printer's name"
description: "To resolve stampante.lan you have to query the home router. Every extra question is an information leak: how to fence it in."
slug: "opensase-nomi-locali"
date: 2026-12-23T20:08:00+01:00
lastmod: 2026-12-23T20:08:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - DNS
    - Privacy
    - Python
keywords:
    - "DNS leak"
    - "split DNS"
    - "systemd-resolved"
    - "NRPT"
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0058"
    description: "Local names while connected."
    website: https://yuky2020.github.io/opensase/adr/0058-local-names-while-connected/
---

## The problem: only the number works

In the [previous chapter]({{< relref "post/opensase-stampante-tunnel" >}}) the printer became reachable
again. But only as `192.168.1.50`. Type `stampante.lan` and nothing.

The reason is DNS. With the tunnel up, every name is asked to the company, and the company has no idea what
your printer is called. Only the home router knows.

The flaw showed up while testing on Windows, and for a while the guide honestly said: "use the address".

## Asking the router is a leak

The obvious solution is to ask the router too. But every DNS question **tells something**. If the hotel
router receives `cartelle-cliniche.corp.example`, it knows who you work for and what
you're opening.

What would be a data leak in another context is, here, the requested feature. So the job isn't to allow it,
it's to **fence it in**: only certain names, only to that router, only from the right program.

## First fence: which names

Only names ending with a listed suffix get out. By default there are four, all typical of home networks:
`lan`, `home`, `home.arpa`, `localdomain`.

The administrator can add more, but not just anything:

- a **public suffix** such as `com` is rejected, otherwise half the Internet would go through the router;
- a name that **contains or is contained** in a company domain is rejected, so internal names stay in the
  tunnel even after a mistake.

## Second fence: who can ask

Opening port 53 towards the router seems enough. But an open port is open **to every program**. Any app
could ask the router for any name, bypassing the company's filters.

```mermaid
flowchart LR
    A["ico:browser App"] --> R["ico:ingranaggi System<br/>DNS service"]
    R -- "stampante.lan" --> L["ico:router Home router"]
    R -- "everything else" --> T["ico:lucchetto Tunnel"]
    X["ico:bug Another program"] -- "port 53" --x L
    style R fill:#fde2e4,stroke:#e63946
```

So the permission isn't for the port, but for **whoever uses it**. On Windows only the system DNS service,
recognised by its identity. On Linux only the `systemd-resolved` user. Apps ask the system, and the system
decides whom to forward to.

## Each system its own way

- **Windows** has a table that maps suffixes to servers, and the most specific entry wins.
- **Linux**, with `systemd-resolved`, lets you assign domains to each network interface. Without it, the
  feature isn't there and the Client writes that once in the log.
- **Android** gives the tunnel a single DNS configuration for all names. There, local names are **not
  supported**, and the guide says so.

I think it matters that the third point is written down. A feature that "usually works" without saying where
it doesn't costs hours to whoever tries it.

## What it doesn't cover

- **A lying router.** It can answer `nas.lan` with whatever address it likes. The damage is limited: if the
  address isn't on the local network, the traffic goes back into the tunnel and under the rules.
- **The privacy of local names.** Whoever runs the network sees them. That's why the list is short.
- **`.local` names.** They use a different mechanism, which announces devices to the whole network. It's off
  by default and is turned on separately.

## Lab

The two decisions: which suffixes to accept and whom to query. Save it as `nomi.py`:

```python
LOCALI = ["lan", "home", "home.arpa", "localdomain"]
AZIENDALI = ["corp.example", "ufficio.lan"]
PUBBLICI = {"com", "it", "org", "co.uk"}  # excerpt of the suffix list


def sotto(nome, suffisso):
    """Confronta etichette intere, non lettere."""
    return nome == suffisso or nome.endswith("." + suffisso)


def controlla(suffisso):
    if suffisso in PUBBLICI:
        return "rifiutato: è un suffisso pubblico"
    for a in AZIENDALI:
        if sotto(suffisso, a) or sotto(a, suffisso):
            return f"rifiutato: si sovrappone a {a}"
    return "accettato"


def risolutore(nome, locali):
    nome = nome.lower().rstrip(".")
    return "router" if any(sotto(nome, s) for s in locali) else "tunnel"


print("suffissi scelti dall'amministratore:")
for s in ("fritz.box", "com", "lan"):
    print(f"  {s:10} {controlla(s)}")

print("chi risponde:")
for n in ("NAS.lan.", "stampante.home", "www.example.com", "banca-lan", "atlan"):
    print(f"  {n:16} {risolutore(n, LOCALI)}")
```

Run it with `python3 nomi.py`:

```text
suffissi scelti dall'amministratore:
  fritz.box  accettato
  com        rifiutato: è un suffisso pubblico
  lan        rifiutato: si sovrappone a ufficio.lan
chi risponde:
  NAS.lan.         router
  stampante.home   router
  www.example.com  tunnel
  banca-lan        tunnel
  atlan            tunnel
```

Two names deserve attention. `banca-lan` and `atlan` end with the letters
"lan", but not with the `.lan` suffix. Comparing letters instead of labels would send them to the router.

In our example `lan` is rejected too, because the company uses `ufficio.lan`. It's awkward, but the
alternative would be asking a café's router where to find an internal server.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Can't you ask the company and, if it doesn't know the name, the router?</summary>
<p>It's the behaviour that seems most convenient, and it's the worst. Every typo and every internal name that's
momentarily unreachable would end up at the router. And disturbing the company DNS would be enough to receive
all the questions. The choice of recipient has to depend on the name, not on the outcome.</p>
</details>
{{< /rawhtml >}}

## Conclusion

When a feature is, by definition, an exception to security, the whole design is in the boundary: who, what,
towards where. And in what is explicitly left out.

Now the laptop talks to the printer. And to another laptop? If you're in the same room, going through a
distant server is a waste. The [next chapter]({{< relref "post/opensase-collegamento-diretto" >}}) tries to connect them directly.

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
