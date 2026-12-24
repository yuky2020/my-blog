---
title: "Which country is an IP address in?"
description: "Blocking traffic by country looks like a simple rule. Behind it there's a table of ranges full of gaps, and an 'I don't know' that opens or closes depending on the sentence."
slug: "opensase-paese-indirizzo"
date: 2026-12-23T20:06:00+01:00
lastmod: 2026-12-23T20:06:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - GeoIP
    - Firewall
    - Python
keywords:
    - "GeoIP"
    - "blocco per paese"
    - "ASN"
    - "ricerca binaria"
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0044"
    description: "Rules by country and ASN."
    website: https://yuky2020.github.io/opensase/adr/0044-geo-asn-criteria/
---

## The problem: a number has no flag

"Block traffic to country X" is one of the most common requests for a firewall. But the firewall sees an
address like `203.0.113.99`, and an address contains no country.

The link has to be looked up in an external table. Addresses are assigned in blocks, and someone collects
which blocks each country uses. OpenSASE uses the free DB-IP files, updated every month.

## A table of ranges

The table doesn't list addresses but **ranges**: from this one to that one, Italy. It's about 30 MB of text,
and on every new connection the right row has to be found in a time nobody notices.

The trick is to treat addresses as numbers and sort the rows. Then you look in the middle, and in the middle
of the half. In measurements made on the project, with the December 2026 files, a lookup takes about
**80 nanoseconds**.

There's a detail that looks like nitpicking. Between one range and the next there are **gaps**: addresses no
row covers. When you find the closest row you still have to check you're inside it, otherwise every gap
inherits its neighbour's country.

## Who evaluates the rule

```mermaid
flowchart LR
    F[("ico:globo Public table")] -- "every week" --> C["ico:server Control Plane"]
    C -- "only the countries named<br/>in the rules" --> E["ico:router Edge<br/>decides"]
    D["ico:telefono Device"] -- "doesn't decide, asks" --> E
    style E fill:#fde2e4,stroke:#e63946
```

As with [categories]({{< relref "post/opensase-categorie-otto-byte" >}}), the device doesn't receive the
table. The Edge decides, and it in turn downloads only the ranges of countries named in some rule. If nobody
mentions Japan, Japan's rows don't travel.

## "I don't know" is an answer

What happens with an address that isn't in the table, or when the table hasn't arrived yet?

The condition **doesn't match**. It sounds obvious, but the effect depends on how the rule is written:

- *"block country X"*: the unknown address **gets through**;
- *"allow only countries A and B, block the rest"*: the unknown address is **blocked**.

The same answer, "I don't know", opens in one case and closes in the other. If you want strict control you
have to write the second one. That's also why the portal shows how long ago the table was loaded.

## Beyond the country: who owns the network

Alongside the country you can use the **autonomous system** number, that is, the organisation that runs that
piece of the Internet. It's often the better question: "all traffic to this hosting provider" is a more
precise criterion than "all traffic to this country".

## What it doesn't cover

- **Geographic truth.** A distributed service answers from dozens of cities with the same address. The table
  assigns it a single country, often that of the registered office.
- **Those who want to hide.** Renting a server in another country costs a few euros. Country blocking cuts
  the noise, it doesn't stop a determined attacker.
- **The country of whoever connects.** The rule looks at the traffic's destination, not at where the user is.

It's a coarse filter and should be treated as one: useful as a first layer, terrible as the only one.

## Lab

A table with four rows, on addresses reserved for documentation. The countries are made up. Save it as
`paesi.py`:

```python
from bisect import bisect_left
from ipaddress import ip_address

# (start, end, country): addresses reserved for documentation
TABELLA = [
    ("192.0.2.0", "192.0.2.127", "IT"),
    ("192.0.2.128", "192.0.2.255", "FR"),
    ("198.51.100.0", "198.51.100.255", "DE"),
    ("203.0.113.0", "203.0.113.99", "JP"),
]
righe = sorted((int(ip_address(b)), int(ip_address(a)), p) for a, b, p in TABELLA)
fini = [r[0] for r in righe]


def paese(ip):
    """La prima riga la cui fine non è prima di ip. Poi si guarda l'inizio."""
    x = int(ip_address(ip))
    i = bisect_left(fini, x)
    if i < len(righe) and righe[i][1] <= x:
        return righe[i][2]
    return None


def decide(ip, regole, predefinita="consenti"):
    for paesi, azione in regole:
        if paese(ip) in paesi:
            return azione
    return predefinita


blocca_jp = [({"JP"}, "blocca")]
solo_europa = [({"IT", "FR", "DE"}, "consenti")]

print("indirizzo        paese  'blocca JP'  'solo IT, FR, DE'")
for ip in ("192.0.2.127", "192.0.2.128", "203.0.113.99", "203.0.113.100"):
    print(f"{ip:16} {paese(ip) or '?':6} {decide(ip, blocca_jp):12} "
          f"{decide(ip, solo_europa, 'blocca')}")
```

Run it with `python3 paesi.py`:

```text
indirizzo        paese  'blocca JP'  'solo IT, FR, DE'
192.0.2.127      IT     consenti     consenti
192.0.2.128      FR     consenti     consenti
203.0.113.99     JP     blocca       blocca
203.0.113.100    ?      consenti     blocca
```

The last row is the one that counts. The address `203.0.113.100` is one
step past the end of the range, and the country is unknown. The first rule lets it through, the second stops
it. Neither has a bug: they answer different questions.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Why search for the end of the range and not the start?</summary>
<p>Either works, as long as you then check the other end. Searching for the first end not smaller than the
address leaves a single comparison: does the start come before it? If so, the address is inside. If not,
we're in a gap. Forgetting that comparison is the classic bug with these tables.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A rule about countries looks like a fact, and it's an estimate taken from someone else's table. It works
well if whoever writes it knows where the answer comes from, and what happens when the answer is missing.

So far we've decided what can go out. The [next chapter]({{< relref "post/opensase-stampante-tunnel" >}}) is about what must *not* go into the tunnel: the
printer two metres from the desk.

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
