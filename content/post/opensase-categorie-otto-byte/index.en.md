---
title: "Six million sites, eight bytes each"
description: "Blocking a category of sites means looking up a huge list on every connection. How to fit it in little memory by throwing away the names."
slug: "opensase-categorie-otto-byte"
date: 2026-12-23T20:03:00+01:00
lastmod: 2026-12-23T20:03:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - DNS
    - Data Structures
    - Python
keywords:
    - "categorie web"
    - "FNV-1a"
    - "ricerca binaria"
    - "filtro DNS"
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0022"
    description: "Web categories from a public list."
    website: https://yuky2020.github.io/opensase/adr/0022-web-categories-ut1/
---

## The problem: a list bigger than everything else

"Block gambling" is a reasonable request. Turning it into domains by hand is impossible.

There are public lists. OpenSASE uses the one from the University of Toulouse, maintained for over twenty
years for French schools. When I integrated it, it had 69 categories and **5.8 million domains**. Just one of
them, the adult one, has 4.6 million.

Normal rules travel inside the signed document that reaches every device. That does not work here: every
phone would download tens of megabytes to look up one line.

## First cut: who needs it?

The phone, actually, does not. Its DNS requests and connections already go through the Edge. It is enough for
the list to live there, and only the **name** of the category travels in the device rules: a few bytes.

The Edge can be lazy too. Every thirty seconds it checks which categories the connected devices use, and asks
only for those.

```mermaid
flowchart LR
    L[("ico:documento Public list<br/>5.8 million names")] -- "once a day" --> C["ico:server Control Plane<br/>the whole list"]
    C -- "only the categories in use" --> E["ico:router Edge"]
    C -- "only the category names" --> D["ico:telefono Device"]
    style E fill:#fde2e4,stroke:#e63946
```

## Second cut: do you really need the names?

The Edge has to answer one question only: *is this name on the list?* To answer it you do not need to keep the
names. A fingerprint is enough.

Each domain becomes a 64-bit number, that is **8 bytes**, whatever its length. The numbers are sorted and
lined up, with no pointers or gaps. To search, you open it in the middle, like a dictionary: even with
millions of entries, a little over twenty comparisons are enough.

The result is about 37 MB for the biggest category, instead of the hundreds a normal structure would take.

## What if two names have the same fingerprint?

It can happen: an innocent site could, by chance, have the same number as a blocked one. How likely is it?

There are 2⁶⁴ possible numbers, and fewer than six million are taken. For any given name the probability is
about **one in three trillion**. It is far more likely that the list itself contains a mistake, and for those
there is the exception list anyway.

The function used, FNV-1a, is not cryptographic. That is fine: it does not have to withstand an adversary, it
only has to spread the names well. Someone who built a domain with the same fingerprint as a blocked one
would only get themselves blocked.

## Subdomains

If `scommesse.example` (`scommesse` means "bets") is on the list, `www.live.scommesse.example` has to be
stopped too. But fingerprints have no family resemblance: change one letter and everything changes.

The solution is to search several times, dropping one label from the left on each round. That is three or four
searches instead of one, and nobody notices.

## What happens when the list is missing

A freshly started Edge may not have the list yet. Blocking everything while waiting would stop the whole
company for a filter that is, by nature, approximate. So here you **let it through**, write the error to the
log and try again.

It is the opposite choice from [TLS inspection]({{< relref "post/opensase-chiave-ispezione" >}}), where you
close. There is no right answer for every control. It depends on what costs more: stopped traffic or
unchecked traffic.

## The slow line bug

After 1.2.0 a defect surfaced. The connection to the Control Plane had a maximum time of 15 seconds, sensible
for small messages. On a slow line, the list did not have time to arrive.

The Edge retried, and was cut off again. Since without the list it lets things through, the filter simply
**did not work**. The fix, shipping in the next release, gives these downloads ten minutes.

A time limit should be chosen based on what you are transferring. And a control that lets traffic through
when it fails needs someone who reads the errors.

## What it does not cover

- **New sites.** A list knows yesterday. That is why there is a separate category for newly registered
  domains.
- **Errors in the list.** False positives and gaps are those of the source. You fix them with exceptions.
- **One address inside a mixed site.** Without inspection you block a whole domain, not one of its pages.

## Lab

Let's compare the two structures on three hundred thousand made-up names. Save it as `elenco.py`:

```python
import sys
import time
from array import array
from bisect import bisect_left

N = 300_000


def fnv1a(nome):
    """FNV-1a a 64 bit: xor con il byte, poi moltiplica."""
    h = 0xCBF29CE484222325
    for b in nome.encode():
        h = ((h ^ b) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


nomi = [f"sito-numero-{i}.example" for i in range(N)] + ["scommesse.example"]
insieme = set(nomi)
elenco = array("Q", sorted(fnv1a(n) for n in nomi))

peso_set = sys.getsizeof(insieme) + sum(sys.getsizeof(n) for n in insieme)
print(f"nomi in un set:     {peso_set / len(nomi):6.1f} byte per nome")
print(f"impronte ordinate:  {elenco.itemsize:6.1f} byte per nome")


def presente(h):
    i = bisect_left(elenco, h)
    return i < len(elenco) and elenco[i] == h


def cerca(host):
    """Prova il nome intero, poi toglie un'etichetta alla volta."""
    host = host.lower().rstrip(".")
    while "." in host:
        if presente(fnv1a(host)):
            return host
        host = host.split(".", 1)[1]
    return None


for host in ("www.live.Scommesse.example.", "scommesse.example.org", "nonscommesse.example"):
    print(f"{host:29} -> {cerca(host)}")

n = 5_800_000
print(f"falso allarme, {n:,} nomi: circa 1 su {2**64 / n:.0e}")
```

Run it with `python3 elenco.py`:

```text
nomi in un set:       94.6 byte per nome
impronte ordinate:     8.0 byte per nome
www.live.Scommesse.example.   -> scommesse.example
scommesse.example.org         -> None
nonscommesse.example          -> None
falso allarme, 5,800,000 nomi: circa 1 su 3e+12
```

The first two lines say that a set of names costs 94.6 bytes per name and the sorted fingerprints 8. The last
one is the false alarm rate, about 1 in 3e+12.

Notice the last two cases. `scommesse.example.org` contains the blocked name but belongs to someone else.
`nonscommesse.example` ends with the same letters, but it is another domain. Working by labels, not by
letters, avoids both mistakes.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Why not a Bloom filter, which takes even less space?</summary>
<p>With one or two bytes per name, a Bloom filter would be wrong far more often: once in a hundred or in a
thousand, not once in three trillion. Over millions of requests a day that would mean blocking sites at
random, with no way to explain why. Here eight bytes are already few enough, and the search stays easy to
understand.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

Before optimising a structure, it pays to ask what question it will be asked. If the answer is just yes or
no, you often no longer need the original data.

A suspicious name can be recognised from a list. A suspicious file has to be opened. In the [next chapter]({{< relref "post/opensase-antivirus-busta" >}}), the antivirus answers
"clean" to a file it knows very well.

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
