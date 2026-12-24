---
title: "Reading the site name without decrypting, and what changes with ECH"
description: "Traffic is encrypted, but the first message still says where you're going. How OpenSASE reads SNI in TCP and QUIC, why it decides before the last piece and what happens with ECH."
slug: "opensase-sni-ech"
date: 2026-12-23T13:11:00+01:00
lastmod: 2026-12-23T13:11:00+01:00
categories:
    - Networking
    - Security
tags:
    - OpenSASE
    - TLS
    - ECH
    - DNS
keywords:
    - SNI
    - Encrypted Client Hello
    - ClientHello
    - QUIC Initial
    - filtro web senza decifrare
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0017"
    description: "Checking the name without decrypting."
    website: https://yuky2020.github.io/opensase/adr/0017-web-saas-control-sni/
  - title: "OpenSASE ADR-0030"
    description: "ECH and HTTP/3."
    website: https://yuky2020.github.io/opensase/adr/0030-ech-and-http3/
  - title: "RFC 9001"
    description: "How QUIC uses TLS; section 5.2 explains the keys of the initial packets."
    website: https://www.rfc-editor.org/rfc/rfc9001
---

## The problem: blocking a name, not an address

The rule says "no gambling sites". But the Edge sees IP addresses go by, and behind the same CDN address
there can be ten thousand different sites.

The first help comes from DNS. The device asks the Edge "where is `esempio.it`?", the Edge answers and takes
note. It works as long as the device asks. But it may not: an address written in the code, a line in
`/etc/hosts`, an answer still cached from yesterday.

The complete way would be to decrypt everything. OpenSASE can do it, but only on request: it needs a CA
installed on every device, and the Edge ends up seeing passwords too. For knowing *where* a connection goes
it's a disproportionate tool.

## The name is written on the envelope

A [TLS]({{< relref "post/tls-deep-dive" >}}) connection opens with a message in the clear, the
**ClientHello**. Inside is the site name, in the **SNI** field. It has to be there, because a server hosting
many sites needs to know which certificate to show before it can encrypt anything.

The Edge reads that field and applies the rules again with the real name. A permit granted for one site can no
longer carry another.

It looks easy: you look at the first packet. It was, before post-quantum. With the ML-KEM key the ClientHello
weighs almost two kilobytes and no longer fits in a single packet. It arrives in pieces, maybe out of order.

## Deciding before the last piece

Here there's a subtle choice. Holding the pieces until the message is complete would slow down every
connection. Forwarding them immediately would mean deciding when the server has already received everything.

The Edge takes a middle way:

- incomplete pieces pass straight away;
- the one that **completes** the message waits for the decision.

If the site is forbidden, the server has received only a useless fragment and the device gets a close.

```mermaid
sequenceDiagram
    participant D as Device
    participant E as Edge
    participant S as Server
    D->>E: ClientHello, part 1
    E->>S: part 1
    D->>E: part 2 (completes the message)
    Note over E: now the name is readable:<br/>forbidden
    E-->>D: close
    Note over S: never had<br/>a whole ClientHello
```

There's one possible trick left: send the last piece first and then the middle one, so that the message gets
completed while the Edge isn't looking. That's why a piece arriving after a gap isn't forwarded. TCP will
resend it, in the right order.

## QUIC: encrypted with a key everyone has

HTTP/3 travels over [QUIC]({{< relref "post/quic-http3-security" >}}), which encrypts the first message too.
At first sight the story ends there.

But at the first packet client and server don't know each other yet, so they can't have a secret. The standard
derives the initial key from two ingredients: a value written in the specification and an identifier written
**in the packet itself**. Anyone in the middle can compute it.

It's not an oversight. That encryption protects against appliances that alter what they don't understand, not
against someone who wants to read. Since December the Edge does exactly this: it computes the public key,
opens the initial packets and finds the name.

## ECH: the envelope inside the envelope

[Encrypted Client Hello]({{< relref "post/encrypted-client-hello" >}}) really does close the gap. The client
encrypts the ClientHello with a key from the server and puts it inside a second message, which carries a
generic name, usually the provider's.

For privacy it's good news: whoever sits in the middle no longer knows which sites you visit. For someone who
has to apply a company rule, the Edge goes blind.

But the client still has to get that key, and it finds it in DNS. If the administrator asks for it, the Edge
resolver strips the ECH key from the answers. The browser doesn't see it and uses the normal method.

It's a choice that takes away privacy, and it has to be said clearly. So it's a tenant option and not a hidden
behaviour. New tenants find it on, together with a policy that blocks everything not expected; existing ones
were left alone.

## What it doesn't cover

- **The client writes the name.** A malicious program can declare one site and talk to another. SNI says what
  the client *claims*. To know more you have to decrypt.
- **Only the name, not the page.** `esempio.it/lavoro` and `esempio.it/giochi` look the same.
- **ECH with an already known key.** If the client has it cached or written in the code, stripping the DNS
  answer doesn't help. The Edge sees only the outer name.
- **DNS inside HTTPS.** To the Edge it's web traffic like any other. If the browser asks for names that way,
  the ECH key arrives anyway. Those resolvers have to be blocked, but a list is never complete.

## Lab

The lab creates a **real** ClientHello with Python's TLS library, without using the network, and extracts the
name. Save it as `sni.py`:

```python
import ssl


def client_hello(nome):
    """Il primo messaggio di un client TLS vero, senza usare la rete."""
    ricevuti, spediti = ssl.MemoryBIO(), ssl.MemoryBIO()
    tls = ssl.create_default_context().wrap_bio(ricevuti, spediti, server_hostname=nome)
    try:
        tls.do_handshake()
    except ssl.SSLWantReadError:
        pass                       # it has spoken, now it waits for the server
    return spediti.read()


class Incompleto(Exception):
    pass


def leggi_sni(dati):
    pos = 0

    def prendi(n):
        nonlocal pos
        if pos + n > len(dati):    # never trust a length you received
            raise Incompleto
        pos += n
        return dati[pos - n:pos]

    def numero(n):
        return int.from_bytes(prendi(n), "big")

    if numero(1) != 22:            # record of type "handshake"
        raise ValueError("non è TLS")
    prendi(4)                      # record version and length
    if numero(1) != 1:             # ClientHello
        raise ValueError("non è un ClientHello")
    prendi(3 + 2 + 32)             # length, version, random number
    prendi(numero(1))              # session id
    prendi(numero(2))              # cipher suites
    prendi(numero(1))              # compression
    fine = numero(2) + pos
    while pos < fine:
        tipo, lunghezza = numero(2), numero(2)
        corpo = prendi(lunghezza)
        if tipo == 0:              # server_name
            return corpo[5:].decode()
    return None


hello = client_hello("www.esempio.it")
print("ClientHello di", len(hello), "byte, sito:", leggi_sni(hello))

# On the network it arrives in pieces: decide only when the name is complete
for n in range(0, len(hello) + 1, 40):
    try:
        print(f"primi {n:4} byte:", leggi_sni(hello[:n]))
        break
    except Incompleto:
        print(f"primi {n:4} byte: ancora incompleto")

try:
    leggi_sni(b"SSH-2.0-OpenSSH_10.0\r\n")
except ValueError as e:
    print("SSH:", e)
```

Run it with `python3 sni.py`:

```text
ClientHello di 1532 byte, sito: www.esempio.it
primi    0 byte: ancora incompleto
primi   40 byte: ancora incompleto
primi   80 byte: ancora incompleto
primi  120 byte: ancora incompleto
primi  160 byte: www.esempio.it
SSH: non è TLS
```

The message exceeds 1500 bytes because of the post-quantum key; with
an OpenSSL older than 3.5 it will be much shorter. Here the name shows up early, but the order of the
extensions is up to the client, and some browsers shuffle it every time. That's why the Edge waits for the
whole message.

Look at the `prendi` function. Every length comes from the network, so from a stranger. If you don't check that
the bytes are really there, a badly written ClientHello becomes a crash, or worse.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if the name can be fake, what's the point of checking it?</summary>
<p>It serves the by far most common case: normal programs behaving normally. A browser doesn't lie about SNI,
because it would get the wrong certificate. For those who lie on purpose there are the other layers: forbidden
addresses, categories on IPs and, where needed, full inspection.</p>
</details>
{{< /rawhtml >}}

## Conclusion

"It's encrypted" doesn't mean "nothing shows". The first message tells a lot, and for years it made filtering
without decrypting possible. ECH is closing that window, and it's right that whoever keeps it open does so in
the open.

When the name isn't enough, you have to look inside. The [next chapter]({{< relref "post/opensase-dlp-pdf" >}}) looks for an IBAN in a PDF, which is harder
than it seems. The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
