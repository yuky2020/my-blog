---
title: "A password you can't tell anyone"
description: "Passkeys don't travel, aren't reused and don't work on lookalike sites. The three properties, rebuilt in a program."
slug: "moda-passkey"
date: 2026-12-24T08:09:00+01:00
lastmod: 2026-12-24T08:09:00+01:00
categories:
    - Security
tags:
    - "Passkey"
    - "Authentication"
    - "Python"
keywords:
    - "passkey"
    - "WebAuthn"
    - "FIDO2"
    - "phishing"
    - "firma digitale"
image: "cover-en.jpg"
toc: true
links:
  - title: "WebAuthn Level 3"
    description: "The W3C specification."
    website: https://www.w3.org/TR/webauthn-3/
---

## The problem: a secret you say out loud

A password is a strange secret: to use it you have to **say it**. You tell it to the site, which receives it. If the site is a good copy, you told it to a thief. If the real site gets breached, someone finds something to work with.

With a passkey you never say the secret. You prove you have it.

## The challenge

```mermaid
sequenceDiagram
    participant S as Site
    participant B as Browser
    participant T as Phone
    S->>B: random challenge
    B->>T: challenge + site name
    Note over T: fingerprint or PIN,<br/>then sign
    T-->>S: signature
    Note over S: verify with the<br/>public key
```

At registration the phone creates **two keys**. The private one stays there. The public one goes to the site, and only serves to check signatures.

At every login the site sends a random number, the phone signs it, the site verifies. The number always changes, so a signature stolen yesterday is worth nothing today.

## The brilliant piece is the browser

Who writes the site name into the signature? Not you, and not the page. **The browser**, which knows which address it is really connected to.

On `bnaca.example` the browser writes `bnaca.example`, and the phone has no key for that name. There is nothing to recognise, nothing to watch out for. Phishing doesn't fail because you are clever: it fails
because there is nothing to steal.

## Lab

A real signature but with small numbers, fit for understanding and not for protecting. Save it as `passkey.py`:

```python
import hashlib
import json
import secrets

# Schnorr signature on a small group: only to understand, not to use.
Q = 2**127 - 1
def primo(n):
    return n > 3 and n % 2 and all(pow(a, n - 1, n) == 1 for a in (2, 3, 5, 7, 11, 13))
k = 2
while not primo(k * Q + 1):
    k += 1
P = k * Q + 1
G = pow(2, k, P)

def h(*x):
    return int.from_bytes(hashlib.sha256(repr(x).encode()).digest()) % Q

class Telefono:
    def __init__(self):
        self.chiavi = {}

    def registra(self, sito):
        self.chiavi[sito] = secrets.randbelow(Q - 1) + 1
        return pow(G, self.chiavi[sito], P)             # only the public one leaves

    def accedi(self, sito_nel_browser, sfida):
        x = self.chiavi.get(sito_nel_browser)
        if x is None:
            return None                                 # no key, no signature
        dati = json.dumps({"origin": sito_nel_browser, "challenge": sfida})
        r = secrets.randbelow(Q - 1) + 1
        R = pow(G, r, P)
        return dati, R, (r + x * h(R, dati)) % Q

def verifica(pubblica, sito, sfida, risposta):
    if risposta is None:
        return "nessuna risposta: il telefono non ha chiavi per quel sito"
    dati, R, s = risposta
    if pow(G, s, P) != R * pow(pubblica, h(R, dati), P) % P:
        return "firma falsa"
    d = json.loads(dati)
    if d["origin"] != sito:
        return "firmata per un altro sito"
    if d["challenge"] != sfida:
        return "sfida vecchia: risposta riciclata"
    return "dentro"

t = Telefono()
pubblica = t.registra("banca.example")
s1, s2 = secrets.token_hex(8), secrets.token_hex(8)
buona = t.accedi("banca.example", s1)
print("accesso normale:   ", verifica(pubblica, "banca.example", s1, buona))
print("risposta riusata:  ", verifica(pubblica, "banca.example", s2, buona))
print("sito sosia:        ", verifica(pubblica, "banca.example", s2,
                                      t.accedi("bnaca.example", s2)))
print("il server conserva:", hex(pubblica)[:20] + "...  (non e' un segreto)")
```

Run it with `python3 passkey.py`:

```text
accesso normale:    dentro
risposta riusata:   sfida vecchia: risposta riciclata
sito sosia:         nessuna risposta: il telefono non ha chiavi per quel sito
il server conserva: 0x302f1bd0f925fb3d3f...  (non e' un segreto)
```

Three lines, three properties:

- the earlier response, reused, is rejected: the **challenge** has changed;
- on the lookalike site **nothing even starts**: the key is missing;
- what the server keeps is public. If it gets stolen, it is no use for getting in.

## The practical questions

- **What if I lose my phone?** Passkeys are usually synced by the password manager or the phone account. So that account becomes very important, and has to be well protected. Those who want more use two
  physical keys.
- **Does the fingerprint go to the site?** No. It unlocks the key on the phone, and stays there.
- **Is it all solved already?** No. As long as a site offers "forgot your password, I'll send you an SMS", the attacker will go through that door.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Is it the same thing as the six-digit code?</summary>
<p>No. You read the code and type it, so a lookalike site can ask you for it and use it immediately. It is much better than a password alone, but it can still be told. A passkey can't.</p>
</details>
{{< /rawhtml >}}

## Conclusion

For years people have been asked to become experts in web addresses. Passkeys remove the question, and that is the best kind of security: the kind that needs no attention.

There you need the network. In the [next chapter]({{< relref "post/moda-local-first" >}}) we do the opposite: two phones on the underground, with no signal, editing the same shopping list.

The full map is on the
[series page]({{< relref "post/di-moda-smontato-la-serie" >}}).
