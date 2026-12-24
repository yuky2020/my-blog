---
title: "Publishing an internal app without opening a port"
description: "An internal application reachable from outside, with zero inbound ports. How the OpenSASE Connector calls the Edge, swaps the HTTP/2 roles and trusts nobody."
slug: "opensase-connector-ztna"
date: 2026-12-23T13:07:00+01:00
lastmod: 2026-12-23T13:07:00+01:00
categories:
    - Networking
    - Security
tags:
    - OpenSASE
    - ZTNA
    - Zero Trust
    - VPN
keywords:
    - ZTNA connector
    - connessione in uscita
    - HTTP/2 invertito
    - accesso applicazioni interne
    - reverse tunnel
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0013"
    description: "Access to private applications through Connectors."
    website: https://yuky2020.github.io/opensase/adr/0013-ztna-connector/
  - title: "OpenSASE ADR-0049"
    description: "UDP applications over the same connection."
    website: https://yuky2020.github.io/opensase/adr/0049-connector-udp/
  - title: "The Connector, explained to whoever installs it"
    description: "Connections, ports and behaviour on failure."
    website: https://yuky2020.github.io/opensase/components/connector/
---

## The problem: one port per service

The intranet lives on a server in the office, and people working from home need it. The two classic routes
share the same flaw:

- **Publish it on the Internet.** An open port is visited by those who use it and by anyone who scans the
  network. If the service has a flaw, they find it first.
- **A traditional VPN.** There is still an open port, the VPN's. And whoever gets in finds themselves *inside
  the network*: they wanted the intranet, they also got the printer, the NAS and the payroll server.

[ZTNA]({{< relref "post/ztna-oltre-la-vpn" >}}) promises better: you access an application, not a network.
But the packets still have to get there. How do you reach a server that listens to nobody?

## The answer: the server does the calling

Almost every firewall lets outbound connections out and blocks inbound ones. OpenSASE puts a small program
next to the application, the **Connector**, which calls the Edge and keeps the line open. When a user wants
the intranet, their request travels over a connection that already exists.

```mermaid
flowchart LR
    U["User"] == "tunnel" ==> E["Edge"]
    C["Connector"] == "1. it calls<br/>outbound TLS" ==> E
    E -. "2. open intranet:443" .-> C
    C --> A[("Intranet")]
    style C fill:#e8f0fe,stroke:#1d6fb8
```

The Connector opens no listening port. Someone scanning the office address finds nothing, because there is
nothing to find.

## The trick: swapping client and server

One problem of form remains. On this connection the Connector is the **client**: it made the call. But it is
the Edge that has requests to make, many at once, one for each user. You need a protocol where whoever
answers the phone asks the questions.

One could have invented one. The choice was lazier and sturdier: use HTTP/2 **backwards**. TLS and HTTP are
two separate layers, and neither forces the other to have the same roles:

| Layer | Connector | Edge |
|---|---|---|
| TCP and TLS | client, calls | server, receives |
| HTTP/2 | **server**, answers | **client**, asks |

Every user connection becomes a `POST /v1/dial` request, with data flowing in both directions. HTTP/2
already contains the things that are hard to write well: many streams on the same line, control of whoever
goes too fast and a ping to notice if the line is dead. The library was already among the project's
dependencies.

## Addresses that do not exist

The user types `intranet.acme.internal` in the browser. What address do they get?

Not the real one. The Edge's DNS answers with a **fake** address, taken from `100.96.0.0/12`, and remembers
which name it tied it to. When a connection to that address arrives, the Edge traces back to the name and
hands it to the right Connector.

It looks like a complication, but it solves two problems:

- **Internal addresses stay internal.** The user never sees them, and cannot try the one next door.
- **Networks can overlap.** Two sites both use `192.168.1.0/24`, like half the world. It does not matter,
  because access goes by name.

## Two checks that do not trust each other

Before passing on a connection, the Edge verifies that the user may use that application on that port. That
might be enough, but there is an uncomfortable question: **what if the Edge were compromised?** It sits on
the Internet, and it is the most exposed piece. With an open line to the office it would be a perfect
springboard.

So the Connector has its own list, received from the Control Plane. If it is asked for something that is not
on it, it refuses. A hostile Edge can use the applications already published, but cannot explore the network.

The same applies to names that lead to `127.0.0.1` or to link-local addresses. An internal page on the
Connector must not become reachable because a DNS gave a bizarre answer.

## The UDP case, with its price

At first only TCP got through. Then came internal DNS, telephony and industrial protocols, which use UDP. The
solution reuses the existing line: each datagram travels in the HTTP/2 stream preceded by its length, two
bytes, just like in the [TCP fallback]({{< relref "post/opensase-wireguard-tls-443" >}}).

The price is known and written into the decision. Underneath there is TCP, so a lost packet also stalls the
ones after it. For a DNS query you do not notice, for a phone call on a network that drops packets you do.

## What it does not cover

- **The Connector sees the traffic.** It is on your network and it opens the connections to the apps: treat
  it like an important server.
- **A vulnerable app stays vulnerable.** It is no longer exposed to the whole Internet, but whoever has
  permission to use it can still attack it.
- **A single Connector is a point of failure.** If it goes down, the app is unreachable. You need two in the
  same group. In any case there is no fallback to public DNS, which would see the internal names.
- **Whole networks.** You publish names and ports, not subnets. There is another component for connecting
  sites.

## Lab

The principle fits in fifty lines: an app, an Edge and a Connector that calls outwards. Save it as
`connector.py`:

```python
import socket
import threading

CONSENTITE = {"intranet:80"}          # the Connector's list
pronto, collegamento = threading.Event(), {}


def app_interna(srv):
    while True:
        c, _ = srv.accept()
        c.recv(1024)
        c.sendall(b"ciao dalla intranet")
        c.close()


def edge(srv):
    """Aspetta che il Connector chiami, poi tiene aperta quella connessione."""
    collegamento["c"], _ = srv.accept()
    pronto.set()


def connector(porta_edge, porta_app):
    s = socket.create_connection(("127.0.0.1", porta_edge))   # OUTBOUND
    while richiesta := s.recv(1024).decode():
        if richiesta not in CONSENTITE:
            s.sendall(b"403 non in lista")
            continue
        with socket.create_connection(("127.0.0.1", porta_app)) as app:
            app.sendall(b"GET /")
            s.sendall(app.recv(1024))


def ascolta():
    s = socket.create_server(("127.0.0.1", 0))
    return s, s.getsockname()[1]


srv_app, porta_app = ascolta()
srv_edge, porta_edge = ascolta()
threading.Thread(target=app_interna, args=(srv_app,), daemon=True).start()
threading.Thread(target=edge, args=(srv_edge,), daemon=True).start()
threading.Thread(target=connector, args=(porta_edge, porta_app), daemon=True).start()
pronto.wait(5)

# From here on the Edge makes the requests, on the connection the Connector opened
for bersaglio in ("intranet:80", "stampante:9100"):
    collegamento["c"].sendall(bersaglio.encode())
    print(f"{bersaglio:16}", collegamento["c"].recv(1024).decode())
```

Run it with `python3 connector.py`:

```text
intranet:80      ciao dalla intranet
stampante:9100   403 non in lista
```

The first line is the intranet saying hello, the second is the printer refused with "403 not on the list".

Look at the two directions. `create_connection` is in the Connector: it does the calling. But the requests
start from the Edge, at the other end of the same line.

The second request shows the double check. The Edge asks for the printer and the Connector refuses, because
it is not on its list. It did not try to connect: it does not even know whether it exists.

It is a toy version. TLS and certificates are missing, it handles one request at a time and it trusts message
boundaries, which TCP does not guarantee.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> is this not the same thing as a reverse SSH tunnel?</summary>
<p>The basic idea, yes: <code>ssh -R</code> also starts from inside and exposes a service outside. What changes
is what surrounds it. An SSH tunnel publishes a port to anyone who can reach it, while here every connection
is tied to a user and a permission. Also, an SSH tunnel lives as long as someone remembers it, and often
nobody knows it is still there.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

Reversing the direction of a connection removes the open port. Reversing the HTTP/2 roles avoids inventing a
protocol. But the part that matters most is the list in the Connector: whoever is inside decides on their own
what to grant, even when the order comes from an ally.

That ally, then, can work for several organisations at once. What happens when the administrator of one tries
to peek into another's network? That is the [next chapter]({{< relref "post/opensase-confini-tenant" >}}). The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
