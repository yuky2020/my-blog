---
title: "One connection, two sites: the request that lies"
description: "The site name is declared twice, and the two versions can differ. Domain fronting, code 421 and the thousand ways to write /admin."
slug: "opensase-richiesta-bugiarda"
date: 2026-12-23T20:02:00+01:00
lastmod: 2026-12-23T20:02:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - HTTP
    - TLS
    - Python
keywords:
    - "domain fronting"
    - "421 Misdirected Request"
    - "SNI Host mismatch"
    - "normalizzazione percorso"
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0018"
    description: "TLS inspection on the Edge."
    website: https://yuky2020.github.io/opensase/adr/0018-tls-inspection/
  - title: "OpenSASE ADR-0023"
    description: "HTTP/2 on the inspected path."
    website: https://yuky2020.github.io/opensase/adr/0023-http2-inspected-path/
---

## The problem: two names for the same request

An HTTPS connection declares the site name twice. The first time at the start, in the clear, in the SNI
field. The second inside the encrypted channel, in the `Host` header of every request.

Usually they match. But nothing forces you to write the same thing:

```text
SNI:   app.example          <- visible to whoever watches the network
Host:  vietato.example      <- visible only to whoever decrypts
```

If the two sites sit on the same shared infrastructure, the server looks at `Host` and answers with the second
one. The check saw an allowed name go by. This technique is called
**domain fronting**.

## Opening it isn't enough

With inspection enabled the Edge sees both names. Looks solved, but it depends on *when* it looks.

A connection can carry dozens of requests, one after another. If the check happens at opening, and then traffic
is let flow, the first request will be innocent and the second won't.

```mermaid
sequenceDiagram
    participant B as Browser
    participant E as Edge
    B->>E: SNI app.example
    E-->>B: allowed
    B->>E: Host app.example, /home
    E-->>B: 200
    B->>E: Host vietato.example
    E-->>B: 421
```

OpenSASE compares the names on **every request**. If `Host` differs from the connection's name, the answer is
`421`, and the log shows `web:host-mismatch`.

Code 421 is called *Misdirected Request* and says exactly that: "you got the wrong connection". An honest
browser, which was reusing a link to save time, opens a new one and everything works. Whoever was cheating
finds themselves facing the check they wanted to avoid.

## The path in disguise

The same game works with the path. The rule says "block `/admin`". The server considers all these lines the
same page:

```text
/admin
//admin
/x/../admin
/ADMIN
/%61dmin
```

A letter-by-letter comparison blocks one in five. So before comparing, the Edge brings the path to a **single
form**: it decodes the characters, resolves the `..`, removes double slashes and ignores upper and lower case.

There's an important detail: the clean form is used only to decide. The request that leaves for the server is
the original one, untouched. A check that corrects what it checks ends up breaking strange but legitimate
sites.

## Closing the side exits

There's still one way to avoid it all: not going through here. Modern browsers are happy to speak HTTP/3,
which travels over UDP and doesn't cross the check.

For devices with web rules, the Edge rejects that traffic. The browser falls back to TCP in an instant, and
the user doesn't notice.

## What it doesn't cover

- **Those who aren't inspected.** Without opening TLS the Edge sees only the first name. Fronting gets through
  there.
- **Differences of opinion.** Every server interprets paths its own way. An application that treats `;` or
  double encoding in a particular way can still see a page different from the one the Edge sees.
- **A prefix is a prefix.** `/admin` also blocks `/administrator`. For the folder alone you write `/admin/`.

## Lab

Six requests, two checks. Save it as `richieste.py`:

```python
from posixpath import normpath
from urllib.parse import unquote


def ingenuo(sni, host, percorso):
    """Guarda il nome della connessione e il percorso così com'è."""
    if sni == "vietato.example" or percorso.startswith("/admin"):
        return "403"
    return "passa"


def attento(sni, host, percorso):
    if host.lower() != sni.lower():
        return "421"  # this connection is for another name
    pulito = normpath("/" + unquote(percorso).lstrip("/")).lower()
    if sni == "vietato.example" or pulito.startswith("/admin"):
        return "403"
    return "passa"


RICHIESTE = [
    ("app.example", "app.example", "/home"),
    ("app.example", "app.example", "/admin"),
    ("app.example", "vietato.example", "/"),
    ("app.example", "app.example", "//admin"),
    ("app.example", "app.example", "/x/../ADMIN/utenti"),
    ("app.example", "app.example", "/%61dmin"),
]

print(f"{'SNI':12} {'Host':16} {'percorso':19} ingenuo  attento")
for sni, host, percorso in RICHIESTE:
    a, b = ingenuo(sni, host, percorso), attento(sni, host, percorso)
    print(f"{sni:12} {host:16} {percorso:19} {a:8} {b}")
```

Run it with `python3 richieste.py`:

```text
SNI          Host             percorso            ingenuo  attento
app.example  app.example      /home               passa    passa
app.example  app.example      /admin              403      403
app.example  vietato.example  /                   passa    421
app.example  app.example      //admin             passa    403
app.example  app.example      /x/../ADMIN/utenti  passa    403
app.example  app.example      /%61dmin            passa    403
```

Four requests out of five among those to be stopped get past the naive check. And none is exotic:
you can write them with `curl` in ten seconds.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Why not simply fix the Host header?</summary>
<p>Because the Edge would have to guess what the client wanted. Rewriting <code>Host</code> with the allowed
name would send the request to a different site from the one asked for, maybe carrying the other site's
cookies. Rejecting is simpler and doesn't break browsers: 421 exists precisely to make them retry.</p>
</details>
{{< /rawhtml >}}

## Conclusion

When a check and a server read the same text in two different ways, the space in between belongs to the
attacker. The job is to shrink that space, not to add rules.

So far the rules concerned one site at a time. But "block gambling" means hundreds of thousands of sites. In
the [next chapter]({{< relref "post/opensase-categorie-otto-byte" >}}) we fit almost six million of them into a handful of memory.

The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
