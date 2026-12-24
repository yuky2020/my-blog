---
title: "Over eighteen yes, date of birth no"
description: "European digital wallets promise to show one piece of data at a time. The mechanism is sealed envelopes and hashes, plus a pinch of salt."
slug: "moda-wallet"
date: 2026-12-24T08:49:00+01:00
lastmod: 2026-12-24T08:49:00+01:00
categories:
    - Security
tags:
    - "Digital Identity"
    - "SD-JWT"
    - "Python"
keywords:
    - "EUDI wallet"
    - "IT-Wallet"
    - "SD-JWT"
    - "selective disclosure"
    - "eIDAS 2"
image: "cover-en.jpg"
toc: true
links:
  - title: "RFC 9901"
    description: "Selective Disclosure for JSON Web Tokens."
    website: https://www.rfc-editor.org/rfc/rfc9901.html
---

## The problem: the document says too much

To get into a venue they ask whether you are an adult. You show a document with name, surname, date and place of birth, address, number and photo. The question was **yes or no**.

In the paper world there is no other way. In the digital one there is, and it is one of the promises of the European identity wallet, which EU member states have to make available by the end of 2026. Italy has its IT-Wallet, inside
the IO app.

## The difficulty

If the city council signs a document with five pieces of data and you delete four, **the signature no longer matches**. A signature covers everything or nothing.

The fix is to sign not the data, but their **hashes**.

```mermaid
flowchart LR
    C["ico:certificato Council"] -- "signs 4 hashes" --> D["ico:documento Document"]
    C -- "4 closed envelopes" --> U["ico:utente You"]
    U -- "document + one envelope" --> B["ico:lente Whoever checks"]
    D --> U
    B --> R["ico:ok Hash present,<br/>signature valid"]
```

Imagine four sealed envelopes, each with one piece of data. The signed document contains only the hashes of the envelopes. At the bar you hand over the document and **one** envelope. The checker opens it, computes the hash and finds it in the list. About the others they only know that
they exist.

The standard is called **SD-JWT**, and it has become RFC 9901.

## Lab

A document, two situations and one attempt at cheating. The lab signature uses a fake shared key: the real one is public key, so everyone can verify and only the council can sign. Save it as `buste.py`:

```python
import base64
import hashlib
import hmac
import json
import secrets

CHIAVE = b"chiave-del-comune"       # fake; in reality there is a public key signature

def b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()

def firma(testo):
    return b64(hmac.new(CHIAVE, testo.encode(), hashlib.sha256).digest())

def busta(nome, valore):
    """Un dato chiuso: sale casuale, nome, valore."""
    return b64(json.dumps([secrets.token_urlsafe(16), nome, valore]).encode())

def impronta(b):
    return b64(hashlib.sha256(b.encode()).digest())

def emetti(dati):
    buste = {k: busta(k, v) for k, v in dati.items()}
    corpo = json.dumps({"iss": "comune.example",
                        "_sd": sorted(impronta(b) for b in buste.values())})
    return (corpo, firma(corpo)), buste

def verifica(documento, mostrate):
    corpo, f = documento
    if not hmac.compare_digest(f, firma(corpo)):
        return "documento falso"
    ammesse = json.loads(corpo)["_sd"]
    r = {}
    for b in mostrate:
        if impronta(b) not in ammesse:
            return "dato non firmato dal comune"
        _, nome, valore = json.loads(base64.urlsafe_b64decode(b + "=" * (-len(b) % 4)))
        r[nome] = valore
    return r

documento, buste = emetti({"nome": "Anna Rossi", "nascita": "1990-04-02",
                           "indirizzo": "via Roma 1", "maggiorenne": True})
print("il documento contiene:", len(json.loads(documento[0])["_sd"]), "impronte, tipo",
      json.loads(documento[0])["_sd"][0][:16] + "...")
print("al bar mostro:  ", verifica(documento, [buste["maggiorenne"]]))
print("in posta mostro:", verifica(documento, [buste["nome"], buste["indirizzo"]]))
print("dato inventato: ", verifica(documento, [busta("maggiorenne", True)]))

senza_sale = {hashlib.sha256(f"1990-{m:02}-{g:02}".encode()).hexdigest(): (g, m)
              for m in range(1, 13) for g in range(1, 32)}
vista = hashlib.sha256(b"1990-04-02").hexdigest()
print("senza sale, la data si indovina:", senza_sale[vista], f"su {len(senza_sale)} prove")
```

Run it with `python3 buste.py`:

```text
il documento contiene: 4 impronte, tipo 2T5GMpud1bCsW2IC...
al bar mostro:   {'maggiorenne': True}
in posta mostro: {'nome': 'Anna Rossi', 'indirizzo': 'via Roma 1'}
dato inventato:  dato non firmato dal comune
senza sale, la data si indovina: (2, 4) su 372 prove
```

At the bar only `maggiorenne` goes through. At the post office, name and address. A homemade envelope is rejected, because its hash isn't in the list.

## What the salt is for

The last line explains the most important detail. A hash can't be reversed, but it **can be guessed**. There are 366 dates of birth in a year. You compute the hash of all of them and compare.

That is why every envelope contains a long random number, the **salt**. Without knowing it, trying dates is useless.

## What stays open

- **Still recognisable.** If you always show the same signed document, two shops can compare signatures and work out that you are the same person. A practical remedy is having many disposable copies.
- **Lending the phone.** The document has to be tied to a key on the device, otherwise one adult can serve the whole class.
- **Asking too much.** The technique lets you show little. If a site demands everything, and you accept, it hasn't helped. Here the rules decide, not cryptography.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Does the council know where I use the document?</summary>
<p>With this mechanism the checker can verify the signature without calling anyone, so it doesn't necessarily have to know. It depends, though, on how revocation checking is done. It is one of the right questions to ask of any system of this kind.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The best privacy isn't promising not to look. It is not having to show.

You can go further still: convince someone you know a secret without showing them anything at all. It looks like a conjuring trick, and it is the last chapter: the [next chapter]({{< relref "post/moda-conoscenza-zero" >}}).

The full map is on the
[series page]({{< relref "post/di-moda-smontato-la-serie" >}}).
