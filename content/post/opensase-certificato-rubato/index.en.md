---
title: "The stolen certificate that renewed itself"
description: "24-hour certificates, automatic renewal, revocation: everything looked fine. Then a test used the old certificate. Three OpenSASE flaws, how they were found and fixed."
slug: "opensase-certificato-rubato"
date: 2026-12-23T12:20:00+01:00
lastmod: 2026-12-23T12:20:00+01:00
categories:
    - Security
    - Networking
tags:
    - OpenSASE
    - PKI
    - mTLS
    - Zero Trust
keywords:
    - certificati a vita breve
    - rinnovo certificati
    - mTLS
    - security testing
    - OpenSASE
image: "cover-en.jpg"
toc: true
links:
  - title: "The test report of 20 November 2026"
    description: "All the checks and the ten flaws, with the fixes."
    website: https://github.com/yuky2020/opensase/blob/main/docs/security/sectest-2026-11-20.md
  - title: "The fix for ST-01 and ST-02"
    description: "Commit bf1bc2a."
    website: https://github.com/yuky2020/opensase/commit/bf1bc2a
  - title: "The fix for ST-10"
    description: "Commit 87df54f."
    website: https://github.com/yuky2020/opensase/commit/87df54f
---

## 20 November

On 20 November 2026 OpenSASE goes public. That same evening a precise exercise starts: an AI agent with the
job of attacking it, as a hostile client or someone who had stolen a laptop would. Every attack becomes a
repeatable test.

First result: 96 checks, 85 passed, 9 flaws. None of high severity. Two of them, though, put together tell a
story worth following, because it can happen to anyone using
[short-lived certificates]({{< relref "post/internal-pki-acme-step-ca" >}}).

## The defence, on paper

Every device has a certificate that lasts 24 hours at most. Before it expires, the device generates a new key
and asks for a new certificate, presenting the current one. The Control Plane records the new serial number
and from then on refuses the old one.

If someone copies the key and certificate, the theft should be useful only until the next renewal. Should.

## Flaw 1: the Edge did not know

The test renews the certificate, then shows up with the old one.

- The **Control Plane** answers 403. Correct.
- The **Edge** answers 200, assigns an address and opens the tunnel.

The Edge was checking the signature chain and the device name, both valid. Nobody had ever told it what the
current serial number was. The rule existed in one component, while the traffic went through the other.

The fix (ST-01) is one more field in the device list the Edge receives: the serial that is valid now.

## Flaw 2: the old certificate could renew itself

This one comes from a kindness. The device asks for a renewal, the Control Plane issues the certificate, but
the response gets lost. The device only holds the old one, which is now superseded: it would be locked out.

To avoid that, the server also remembered the **previous** serial and allowed it to renew again. Reasonable.
One question was missing, though: *until when?*

```mermaid
sequenceDiagram
    participant D as Device
    participant CP as Control Plane
    participant L as Thief (has cert 1)
    D->>CP: renewal with cert 1
    CP->>D: cert 2
    D->>CP: using cert 2, all good
    L->>CP: renewal with cert 1
    Note over CP: "must be a lost response"
    CP->>L: cert 3, now the current one
    D->>CP: using cert 2
    CP->>D: 403
```

The thief starts from an already discarded certificate and ends up with the good one. The owner is out. From
there the thief renews forever, like any device: the 24-hour expiry no longer stops them.

The fix (ST-02) uses information the server already had. If the device shows up with the **new** certificate,
the response was not lost. At that moment the previous serial can be forgotten.

The lost response case still works. The window for abusing it closes at the first use of the new certificate.

## Flaw 3: found while checking the fixes

With the flaws fixed, the test is run again. And another one pops up.

The thief opens the tunnel with certificate 1 *before* the renewal. The device renews, the Edge receives the
new serial... and the tunnel stays up. The check only happened when a session was opened, not on sessions
already open.

Here too the obvious solution, closing immediately, was wrong. An honest device that has just renewed is in
exactly the same situation: old tunnel, new certificate. Closing immediately would mean interrupting everyone
at every renewal.

The honest device, however, redoes the session every 10 minutes, when it rotates the
[post-quantum key]({{< relref "post/opensase-wireguard-post-quantum" >}}), and presents the new certificate
then. So (ST-10) the Edge records the serial of each session and, if it stays superseded for longer than one
rotation plus a minute, closes it. Eleven minutes instead of a maximum of 24 hours.

With an explicit revocation the tunnel already dropped before the fix. This case concerns someone who has
been robbed and does not know it.

## Three flaws, one cause

| Flaw | The rule existed | Where it was missing |
|---|---|---|
| ST-01 | superseded certificate = refused | on the Edge |
| ST-02 | the previous one can retry | a limit on when |
| ST-10 | the Edge checks the serial | on sessions already open |

The cryptography worked every time. What was missing was the same thing each time: applying the rule in all
the places and at all the moments where it is needed.

A note on method, because it is the most reusable part. A test that expects a refusal is dangerous: it passes
even if the server is switched off. So every check in the suite has a **positive control**: the refusal only
counts if the same run has shown it can also see a success. This is not theory: in one of the runs a test
passed for the wrong reason, and since then those checks only accept an explicit 403.

## Lab

Flaw 2 can be reproduced in a few lines of Python, with no network or real certificates. Save it as
`renew.py`:

```python
import itertools


class Registro:
    """Registro minimo dei certificati: un seriale corrente e il precedente."""

    def __init__(self, corretto):
        self.corretto = corretto
        self.seriali = itertools.count(1)
        self.corrente = next(self.seriali)
        self.precedente = None

    def usa(self, seriale):
        if seriale != self.corrente:
            return False
        if self.corretto:
            self.precedente = None  # the new one works: the old one is no longer needed
        return True

    def rinnova(self, seriale):
        if seriale == self.corrente:
            self.precedente = seriale
        elif seriale != self.precedente:
            return None
        self.corrente = next(self.seriali)
        return self.corrente


for corretto in (False, True):
    r = Registro(corretto)
    rubato = r.corrente                    # the attacker copies certificate 1
    r.rinnova(rubato)                      # the device renews: response lost
    legittimo = r.rinnova(rubato)          # retries with the old one: must work
    assert r.usa(legittimo)                # and uses the new one
    preso = r.rinnova(rubato)              # now the attacker tries
    print("corretto" if corretto else "difettoso",
          "| attaccante ottiene:", preso,
          "| il proprietario entra:", r.usa(legittimo))
```

Run it with `python3 renew.py`:

```text
difettoso | attaccante ottiene: 4 | il proprietario entra: False
corretto | attaccante ottiene: None | il proprietario entra: True
```

In the flawed version (`difettoso`) the attacker gets certificate 4 and the owner is locked out. In the fixed
one (`corretto`) the attacker gets nothing and the owner gets in.

The difference is one line, `self.precedente = None`. Try removing it from `usa` and putting it in `rinnova`
instead: the attack still fails, but the lost response case breaks and the script stops with an `AssertionError`.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> what if the thief renews before the owner uses the new certificate?</summary>
<p>Then the thief wins the race, and the fix does not prevent it. If two parties hold the same key, the server
has no way of knowing which one is legitimate. The effect changes, though: the real device is refused right
away, so the theft gets noticed instead of staying hidden. At that point you need revocation and a new
enrolment. To prevent the theft you have to stop the key from being copied, by keeping it in hardware that
will not let it out, such as a TPM.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

If you renew certificates automatically, three questions are enough to find these problems in your own setup:

1. Who checks that a certificate is still the **current** one, on top of being signed and not expired?
2. Can a superseded certificate get a new one? Until when?
3. What happens to connections opened before the renewal?

The ten flaws from that day are all closed, and the tests have stayed in the suite. In the
[next chapter]({{< relref "post/opensase-wireguard-tls-443" >}}) we leave the lab: a hotel network that blocks UDP, and a tunnel that has to work anyway.
The full map is on the [series page]({{< relref "post/opensase-la-serie" >}}).
