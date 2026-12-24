---
title: "The signature was valid, the administrator wasn't"
description: "An intern adds a line next to a signed document and becomes an administrator. The signature wrapping attack against SAML, rebuilt in miniature."
slug: "opensase-saml-firma"
date: 2026-12-23T20:17:00+01:00
lastmod: 2026-12-23T20:17:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - SAML
    - XML
    - Python
keywords:
    - "XML signature wrapping"
    - "SAML"
    - "SSO"
    - "firma XML"
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0047"
    description: "Sign-in with SAML 2.0."
    website: https://yuky2020.github.io/opensase/adr/0047-saml/
---

## The problem: the signature is valid, the document isn't

SAML is the protocol many companies use to run single sign-on. The identity provider hands the browser an XML
document: "this person is the intern, group readers", signed. The browser takes it to the application, which
checks the signature and opens up.

The document passes through the user's hands. Modifying it is useless, because the signature would no longer
match. But what if, instead of modifying it, they **added something next to it**?

## The attack: the double envelope

An XML signature doesn't necessarily cover the whole document. It contains a reference: "I sign the element
with identifier `a1`". The rest isn't covered.

So the intern takes their response, real and signed, and slips **in front of it** a second statement: "this
person is an administrator". Unsigned.

```mermaid
flowchart TB
    subgraph R["SAML response"]
        F["ico:attaccante a2: administrator<br/>no signature"]
        V["ico:certificato a1: reader<br/>valid signature"]
    end
    R --> C1["ico:lente Signature check<br/>finds a1: valid"]
    R --> C2["ico:documento Data read<br/>takes the first: a2"]
    C1 --> X["ico:allarme Access as administrator"]
    C2 --> X
    style X fill:#fde2e4,stroke:#e63946
```

The application asks two questions. "Is there a valid signature?" Yes, the one on `a1`. "What does the document
say?" And it reads the first statement, `a2`. Both answers are correct. Together they're a disaster.

It's called **XML signature wrapping**, it has been known for many years and it has hit quite a few widely used
libraries.

## The defence

The principle is just one: **you read only what you verified**. The signature check must not answer "yes", but
return *the element* that is signed, and the rest of the program must work on that.

OpenSASE uses an existing library for the cryptographic part, with strict settings:

- the response must correspond to a **request that started from us**, remembered for ten minutes;
- recipient and audience must be the right ones, so as not to accept documents made for another application;
- signatures with **SHA-1** are rejected;
- clocks can differ by two minutes at most.

The last point required extra code: the library allows three, with a global setting. Instead of changing it for
everyone, the check is redone separately.

## Trust, but test

Using a library doesn't close the matter. It can be misconfigured, and an update can change its behaviour. So
among the tests there's a fake provider that builds **malicious responses**: the false statement before the real
one, after it, or slipped into an already signed response. And then the one with SHA-1 and the one without a
signature.

Each of them must be rejected. If one day one got through, the build would break, not someone's company.

## What it doesn't cover

- **A compromised provider.** If the signing key is stolen, every lie is authentic.
- **Single logout.** Closing the session at the provider doesn't close the portal session, which lasts at most
  one hour.
- **Provider-initiated sign-in.** Many companies have a panel with app icons. That doesn't work here, by choice:
  without a request from us there's no way to check what the document is answering.

## Lab

The attack in miniature. The format is made up and the signature is an HMAC, to stay within the standard
library. Save it as `busta_doppia.py`:

```python
import hashlib
import hmac
import xml.etree.ElementTree as ET

CHIAVE = b"chiave del provider"  # HMAC instead of RSA, for brevity


def impronta(asserzione):
    copia = ET.fromstring(ET.tostring(asserzione))
    for f in copia.findall("Firma"):
        copia.remove(f)
    return hmac.new(CHIAVE, ET.tostring(copia), hashlib.sha256).hexdigest()


def asserzione(id_, utente, gruppo, firmata):
    a = ET.Element("Asserzione", ID=id_)
    ET.SubElement(a, "Utente").text = utente
    ET.SubElement(a, "Gruppo").text = gruppo
    if firmata:
        valore = impronta(a)
        ET.SubElement(a, "Firma", Rif=id_).text = valore
    return a


def firmate(doc):
    for a in doc.iter("Asserzione"):
        f = a.find("Firma")
        if f is not None and f.get("Rif") == a.get("ID"):
            if hmac.compare_digest(f.text, impronta(a)):
                yield a


def ingenuo(doc):
    """'C'è una firma valida?' e poi legge la prima asserzione."""
    if not list(firmate(doc)):
        return "rifiutato"
    a = doc.find("Asserzione")
    return f"{a.findtext('Utente')} ({a.findtext('Gruppo')})"


def attento(doc):
    """Una sola asserzione, e si leggono solo i dati firmati."""
    tutte, buone = list(doc.iter("Asserzione")), list(firmate(doc))
    if len(tutte) != 1 or len(buone) != 1:
        return "rifiutato"
    return f"{buone[0].findtext('Utente')} ({buone[0].findtext('Gruppo')})"


vera = asserzione("a1", "stagista", "lettori", firmata=True)
falsa = asserzione("a2", "stagista", "amministratori", firmata=False)

onesta, avvolta = ET.Element("Risposta"), ET.Element("Risposta")
onesta.append(vera)
avvolta.extend([falsa, vera])

for nome, doc in (("onesta", onesta), ("avvolta", avvolta)):
    print(f"{nome:8} ingenuo: {ingenuo(doc):28} attento: {attento(doc)}")

vera.find("Gruppo").text = "amministratori"
print("modificata e basta:", ingenuo(onesta))
```

Run it with `python3 busta_doppia.py`:

```text
onesta   ingenuo: stagista (lettori)           attento: stagista (lettori)
avvolta  ingenuo: stagista (amministratori)    attento: rifiutato
modificata e basta: rifiutato
```

The naive reader promoted an
intern to administrator, **without anyone breaking the cryptography**. The last line confirms it: touching the
signed document doesn't work. Adding a neighbour to it does.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Why not write a simpler, homemade XML reader?</summary>
<p>Because XML is full of corners: comments, namespaces, equivalent forms of the same text. The signature is
computed over a "canonical" version of the document, and every difference between the verifier and the reader is
a possible hole. This is the case where it pays to use a well-known library, pin its version and test it with
nasty documents.</p>
</details>
{{< /rawhtml >}}

## Conclusion

"The signature is valid" is never a complete sentence. The object is missing: valid **over what**? If the program
can't answer, it has verified nothing.

The same question returns in the [next chapter]({{< relref "post/opensase-edge-senza-rete" >}}), with a file on disk instead of an XML document. There the signature was valid, and
the key to check it was inside the file.

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
