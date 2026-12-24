---
title: "Where you keep the key that can impersonate every site"
description: "Inspecting HTTPS traffic takes a key that can pose as any site. How OpenSASE splits it in three, and why stealing one piece lasts a week at most."
slug: "opensase-chiave-ispezione"
date: 2026-12-23T20:01:00+01:00
lastmod: 2026-12-23T20:01:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - TLS
    - PKI
    - Python
keywords:
    - "TLS inspection"
    - "certificato intermedio"
    - "PKI"
    - "path length"
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0018"
    description: "TLS inspection on the Edge."
    website: https://yuky2020.github.io/opensase/adr/0018-tls-inspection/
---

## The problem: a key that can impersonate anyone

To check what is inside HTTPS traffic, someone has to open it. The mechanism is well known: the Edge answers
the browser in place of the site, with a certificate created on the fly, and opens a second connection to the
real site. I described it in
[TLS inspection]({{< relref "post/tls-inspection-forward-proxy" >}}).

For the browser to accept that certificate, a company **root** has to be installed on the device. And whoever
holds the key to that root can pose as any site: the bank, the email, the doctor's website.

So the interesting question is not how you inspect. It is **where that key lives**, and what happens the day
an Edge is compromised.

## The easy road

The simplest solution is to copy the root onto every Edge. It works right away, and it is terrible. Edges are
the most exposed machines: they sit on the Internet and read traffic from strangers. If one falls, the root
has to be replaced on **every device** in the company, one by one.

## Three levels, three lifetimes

OpenSASE splits the power into three pieces.

```mermaid
flowchart TB
    R["ico:lucchetto Tenant root<br/>never leaves the Control Plane"] -- "signs, every 7 days at most" --> I["ico:server Edge intermediate<br/>key created on the Edge"]
    I -- "signs, on the fly" --> F["ico:certificato Site certificate<br/>valid 24 hours"]
    F --> B["ico:browser Browser"]
    style R fill:#fde2e4,stroke:#e63946
```

1. The **root** stays on the Control Plane, where user traffic does not pass.
2. Each Edge creates its own key and asks for an **intermediate certificate**. It is valid for 7 days. The
   Control Plane signs it only if that Edge really serves that tenant and the tenant has turned inspection on.
3. With the intermediate, the Edge signs the **site certificates**, valid for 24 hours.

The intermediate carries one more constraint, a *path length* of zero: it can sign sites, but not other
authorities. Without it, whoever steals that key could create their own long-lived authority.

The result is damage with an expiry date. Whoever steals everything from an Edge can impersonate sites for a
week at most, and only towards the devices of the tenants served by that Edge. The roots on the devices stay
where they are.

## Two separate worlds

OpenSASE also has other certificates, the ones devices and Edges use to recognise each other. It would have
been easy to use the same authority for everything.

Instead they are separate, in both directions. The inspection root cannot vouch for the identity of a device.
The device authority cannot impersonate a website. A key stolen on one side does not open the other.

## What if the Edge does not have the certificate?

The Control Plane may be unreachable right at the first connection. At that point you can let the traffic
through without looking at it, or close it.

Here OpenSASE **closes**. A company that asked for inspection must not find out a month later that for a few
hours there was none. The connection drops and the log shows the reason, `web:inspection-unavailable`.

The same goes in the other direction: if the real site's certificate is not valid, the Edge answers with an
error. The browser can no longer see it, so it is up to the Edge not to hide it.

## What it does not cover

- **The week.** For seven days a stolen key works. Shortening the lifetime reduces the damage, but also the
  time an Edge can go without the Control Plane.
- **Privacy.** Guarding the key well does not make inspection any less invasive. That is why it is off by
  default, is turned on per tenant and has a list of sites never to open, such as banks and healthcare.
- **Apps with pinned certificates.** They refuse the company root, and many Android apps ignore
  user-installed ones. They go on the exception list.

## Lab

Let's build the chain and put ourselves in the shoes of whoever stole the Edge key. You need the
`cryptography` library. Save it as `catena.py`:

```python
from datetime import datetime, timedelta, timezone

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

ORA = datetime.now(timezone.utc)


def nome(n):
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, n)])


def firma(soggetto, chiave, emittente, chiave_em, giorni, livelli):
    """livelli: quante CA possono stare sotto. None = non è una CA."""
    ca = x509.BasicConstraints(livelli is not None, livelli)
    return (x509.CertificateBuilder()
            .subject_name(nome(soggetto)).issuer_name(nome(emittente))
            .public_key(chiave.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(ORA).not_valid_after(ORA + timedelta(days=giorni))
            .add_extension(ca, critical=True)
            .sign(chiave_em, hashes.SHA256()))


def verifica(catena, radice, quando):
    """catena: dalla foglia in su, senza la radice."""
    for i, cert in enumerate(catena):
        sopra = catena[i + 1] if i + 1 < len(catena) else radice
        vincoli = sopra.extensions.get_extension_for_class(x509.BasicConstraints).value
        if not vincoli.ca:
            return "rifiutata: chi firma non è una CA"
        if vincoli.path_length is not None and i > vincoli.path_length:
            return "rifiutata: troppe CA in fila"
        if quando > cert.not_valid_after_utc:
            return "rifiutata: scaduta"
        try:
            cert.verify_directly_issued_by(sopra)
        except InvalidSignature:
            return "rifiutata: firma sbagliata"
    return "accettata"


k_radice, k_edge, k_foglia, k_ladro = (ec.generate_private_key(ec.SECP256R1())
                                       for _ in range(4))
radice = firma("Radice Acme", k_radice, "Radice Acme", k_radice, 3650, 1)
edge = firma("Edge 1", k_edge, "Radice Acme", k_radice, 7, 0)
foglia = firma("sito.example", k_foglia, "Edge 1", k_edge, 1, None)

print("sito visitato oggi:       ", verifica([foglia, edge], radice, ORA))

# The thief has the Edge key. Tries to make a CA that lasts ten years
sua = firma("CA del ladro", k_ladro, "Edge 1", k_edge, 3650, 0)
falso = firma("banca.example", k_foglia, "CA del ladro", k_ladro, 3650, None)
print("CA nascosta sotto l'Edge: ", verifica([falso, sua, edge], radice, ORA))

# Or signs a very long certificate directly
lungo = firma("banca.example", k_foglia, "Edge 1", k_edge, 3650, None)
print("foglia di dieci anni oggi:", verifica([lungo, edge], radice, ORA))
dopo = ORA + timedelta(days=8)
print("la stessa tra otto giorni:", verifica([lungo, edge], radice, dopo))
```

Run it with `python3 catena.py`:

```text
sito visitato oggi:        accettata
CA nascosta sotto l'Edge:  rifiutata: troppe CA in fila
foglia di dieci anni oggi: accettata
la stessa tra otto giorni: rifiutata: scaduta
```

In order: a site visited today is accepted, a CA hidden under the Edge is refused (too many CAs in a row), a
ten-year leaf is accepted today, and the same one is refused as expired in eight days.

Look at the third line. With the stolen key you really can sign a ten-year certificate, and today it is
accepted. But every certificate is worth as much as the **whole** chain above it: once the intermediate
expires, that one falls too.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Why not revoke the stolen certificate, instead of waiting for it to expire?</summary>
<p>Revocation works if whoever verifies goes and checks it, and browsers do not do that reliably, least of all
for a private company root. A short expiry does not depend on anyone's goodwill. It is the same reason why
public certificates also last less and less.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

You cannot make a key like that harmless. You can decide how many copies exist, how long they last and what
stays standing when you lose one.

Once the traffic is open, the Edge reads the actual request. And it finds that the request can lie: in the
[next chapter]({{< relref "post/opensase-richiesta-bugiarda" >}}) a connection opened for one site asks for another.

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
