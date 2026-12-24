---
title: "The laptop that answers 'I don't know'"
description: "Checking a device's state means handling three answers, not two. And remembering that to a computer 9 can be bigger than 10."
slug: "opensase-stato-dispositivo"
date: 2026-12-23T20:15:00+01:00
lastmod: 2026-12-23T20:15:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - Zero Trust
    - Endpoint
    - Python
keywords:
    - "device posture"
    - "zero trust"
    - "confronto versioni"
    - "conformità dispositivi"
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0035"
    description: "Device posture."
    website: https://yuky2020.github.io/opensase/adr/0035-device-posture/
---

## The problem: right identity, wrong computer

The person is the real one, the certificate is valid. But the laptop has a four-year-old operating system,
an unencrypted disk and no screen lock. Left on a train, it hands everything to whoever finds it.

Knowing *who* connects isn't enough. You also need to know **in what condition**. It's called *device
posture*.

## What gets asked

The Client collects a few signals: system and program version, encrypted disk, screen lock, firewall on
Windows, device managed by the company. It sends them at connection time and then every fifteen minutes, or
immediately if something changes.

Only data the system offers without special permissions. No list of installed apps, no files.

## Three answers, not two

"Is the disk encrypted?" looks like a yes or no question. In practice there are three answers: yes, no and
**I don't know**. Some systems don't expose the information, others refuse it.

Treating "I don't know" as "no" punishes people who did nothing wrong. Treating it as "yes" hands out a way
to pass: just don't answer. OpenSASE keeps the three cases separate in the report, and then applies a sharp
rule: **if the requirement is mandatory, "I don't know" isn't enough**.

The same goes for total silence. A device that has never sent a report fails every check. With one practical
exception: in the first ten minutes after enrolment nothing triggers, because the first report needs time to
arrive.

## Nine is bigger than ten

The minimum version hides a classic trap. Versions are text, and in text `"10.0"` comes **before** `"9.0"`,
because 1 comes before 9. A check written in a hurry blocks those who are up to date and lets in those who
aren't.

They have to be compared number by number, treating missing pieces as zero: `14` and `14.0.0` are equal.

## Restrict, don't expel

What to do with whoever fails? Closing everything looks strict, but has a flaw: to update the system you need
the network.

```mermaid
flowchart LR
    D["ico:portatile Device"] -- "report" --> C{"Control Plane"}
    C -- "compliant" --> OK["ico:ok Normal rules"]
    C -- "fails" --> R["ico:scudo Restricted rules<br/>only to remediate"]
    R -- "update and retry" --> D
    style R fill:#fde2e4,stroke:#e63946
```

The device receives a **restricted** document: no internal apps, everything blocked, except DNS, the Control
Plane and the sites needed to remediate. The app shows what's wrong and how to fix it. As soon as the report
is compliant again, the normal rules arrive.

The nice part is that no new control point was needed. Client and Edge already enforce the signed document.
Only the content changes here.

## What it doesn't cover

- **Liars.** It's the most important limit. The report arrives on an authenticated channel, so it comes from
  that device, but it's written by a program running *on that device*. Whoever controls it can declare
  whatever they like.
- **Real proof.** That would need a chip that attests the system's state. It's planned further on, it isn't
  there today.
- **A system that's updated but infected.** These signals measure good habits, not infections.

Posture raises the bar for those acting in good faith. It doesn't stop those who aren't, and the project's
threat model says so.

## Lab

Four devices and a version comparison. Save it as `stato.py`:

```python
def versione(v):
    parti = [int(p) if p.isdigit() else 0 for p in v.removeprefix("v").split(".")]
    return parti + [0] * (4 - len(parti))


print("'10.0' < '9.0' come testo:  ", "10.0" < "9.0")
print("'10.0' < '9.0' come numeri: ", versione("10.0") < versione("9.0"))
print("'14' uguale a '14.0.0':     ", versione("14") == versione("14.0.0"))

RICHIESTI = ["disco cifrato", "blocco schermo"]
MINIMA = "14"


def falliti(rapporto):
    if rapporto is None:  # never received anything
        return ["versione"] + RICHIESTI
    esito = []
    if versione(rapporto["versione"]) < versione(MINIMA):
        esito.append("versione")
    # None means "I don't know", and that is not enough
    return esito + [c for c in RICHIESTI if rapporto.get(c) is not True]


DISPOSITIVI = {
    "Anna": {"versione": "15", "disco cifrato": True, "blocco schermo": True},
    "Bruno": {"versione": "9.0", "disco cifrato": True, "blocco schermo": True},
    "Carla": {"versione": "14.0", "disco cifrato": None, "blocco schermo": True},
    "Dario": None,
}
for nome, r in DISPOSITIVI.items():
    f = falliti(r)
    print(f"{nome:6} {'in regola' if not f else 'limitato: ' + ', '.join(f)}")
```

Run it with `python3 stato.py`:

```text
'10.0' < '9.0' come testo:   True
'10.0' < '9.0' come numeri:  False
'14' uguale a '14.0.0':      True
Anna   in regola
Bruno  limitato: versione
Carla  limitato: disco cifrato
Dario  limitato: versione, disco cifrato, blocco schermo
```

Bruno has version 9 and gets stopped, but with a text comparison `"9.0"` would have come out newer than
`"14"`. Carla has everything in order except one "I don't know", and the system tells her by name. It's the
difference between a ban and a hint.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> If you can lie, what's it for?</summary>
<p>For almost everything else. Most risky laptops don't belong to an attacker, but to someone who has put off
the update for months. For them a clear warning and reduced access work. The mistake would be presenting this
check as a guarantee.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A useful check doesn't have to be infallible. It has to say precisely what it knows, what it doesn't know, and
leave open the road back to compliance.

The device is fine. But is it still the right person at the keyboard? In the [next chapter]({{< relref "post/opensase-accedi-di-nuovo" >}}) an important app
asks again.

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
