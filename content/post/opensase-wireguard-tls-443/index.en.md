---
title: "When the hotel blocks UDP: WireGuard inside TLS on 443"
description: "The Wi-Fi only lets port 443 through and WireGuard uses UDP. How OpenSASE falls back to TCP, how it works out when to go back, and the two bugs born from the network's silence."
slug: "opensase-wireguard-tls-443"
date: 2026-12-23T12:53:00+01:00
lastmod: 2026-12-23T12:53:00+01:00
categories:
    - Networking
    - Security
tags:
    - OpenSASE
    - WireGuard
    - TLS
    - VPN
keywords:
    - WireGuard su TCP
    - WireGuard porta 443
    - UDP bloccato
    - TCP over TCP
    - ALPN
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0056"
    description: "The decision, the limits and the chosen timings."
    website: https://yuky2020.github.io/opensase/adr/0056-wireguard-over-tls-443/
  - title: "The fallback state machine"
    description: "The fallback.go file, a little over a hundred lines."
    website: https://github.com/yuky2020/opensase/blob/main/mobile/fallback.go
  - title: "RFC 7301"
    description: "ALPN, choosing the protocol inside the TLS handshake."
    website: https://www.rfc-editor.org/rfc/rfc7301
---

## The problem: a network that only knows the web

You're at a hotel. The browser works, the VPN doesn't. Many guest networks only let out what's needed to
browse, that is, TCP port 443. WireGuard speaks only UDP: its packets leave and nobody answers.

OpenSASE's first design already had a plan for this case: wrap the tunnel in QUIC, the modern web protocol.
It looked perfect, until you look at where [QUIC]({{< relref "post/quic-http3-security" >}}) travels: on UDP
443. Where UDP is blocked, it's blocked too. It really had to be TCP.

## Why TCP is the last choice

Running a tunnel over TCP has a well-known cost. Inside the tunnel there are almost always other TCP
connections, so if a packet is lost two of them retransmit it: the outer connection and the inner one, which
meanwhile only sees a delay and slows down. On a lossy network you feel the effect, as we already saw with
[SSH tunnels]({{< relref "post/ssh-tunneling-pivoting" >}}).

Hence the rule: **UDP when you can, TCP when you must, and back to UDP as soon as possible**. The transport is
the easy part. The hard one is working out which of the three cases you're in.

## One port, two protocols

The Edge already has a TLS server: the one the client opens the session on and derives the
[post-quantum key]({{< relref "post/opensase-wireguard-post-quantum" >}}). The fallback tunnel uses the same
port.

What tells the two uses apart is **ALPN**, the TLS field where the client declares which protocol it wants to
speak. Browsers use it to choose HTTP/2. Here `h2` leads to the APIs, while `opensase-wg/1` leads to the
tunnel.

```mermaid
flowchart LR
    C["Client"] -->|"UDP 51820<br/>first choice"| W["WireGuard<br/>on the Edge"]
    C -->|"TLS 443<br/>opensase-wg/1"| T["TCP tunnel"]
    C -->|"TLS 443<br/>h2"| A["Session API"]
    T --> W
    style W fill:#fde2e4,stroke:#e63946
```

WireGuard doesn't notice a thing. Same keys, same handshake, same encrypted packets: only who carries them
changes. If the client switches from one transport to the other, the Edge follows it with the roaming
WireGuard has built in, because it always answers on the path the last authentic packet came from.

One detail remains. UDP delivers messages, TCP delivers a stream of bytes without boundaries. So in front of
every packet there's its length, in two bytes. That's the whole protocol:

```text
┌───────────┬──────────────────────┬───────────┬─────────────
│ lunghezza │ pacchetto WireGuard  │ lunghezza │ pacchetto …
│  2 byte   │     n byte           │  2 byte   │
└───────────┴──────────────────────┴───────────┴─────────────
```

## Deciding when to switch

A network that blocks UDP doesn't say so: it drops the packets and stays quiet. The client can only wait and
draw conclusions. These are the rules:

| Situation | What the client does |
|---|---|
| New network, no reply over UDP for 5 seconds | switches to TCP |
| UDP was working, silence for 135 seconds | switches to TCP |
| It has been on TCP for 5 minutes | probes UDP, without stopping traffic |
| The probe gets no reply within 150 seconds | stays on TCP, doubles the wait (up to 30 minutes) |
| The network changes | starts over from UDP |

The 135 seconds are not a random number. When there's traffic WireGuard renews the handshake every two
minutes. A lower limit would mistake a normal pause between two renewals for a fault.

During the probe, traffic stays on TCP. Only a copy of the small packets goes over UDP: handshake and
keepalive. If even a single reply comes back, UDP works and we switch. If it doesn't, the user has noticed
nothing.

The doubling wait protects against unstable networks. Without it, the client would keep bouncing between the
two transports.

## The first bug: silence is not a block

The 5-second rule looked harmless. Then this case came up: perfect network, UDP open, tunnel idle because
nobody is using the device. The Wi-Fi changes, the client restarts from UDP and waits for proof that it
works.

Nothing arrives. Not because UDP is blocked, but because the Edge **has nothing to say**. After 5 seconds the
client concluded "blocked" and moved to the slow road, on a network that was perfectly fine.

The fix is to ask a question instead of listening: when UDP needs verifying, the client starts a handshake.
The Edge has to answer that. Now silence means something.

## The second bug: the dead connection that looked alive

The laptop goes to sleep with the tunnel on TCP. On waking the router has forgotten that connection. For the
operating system, though, it's still open: nobody sent a close. The client keeps writing and TCP patiently
retransmits. The tunnel could stay mute for three minutes.

The instinctive solution is a read timeout: if nothing arrives for a while, close. But that's the first bug
again. On an idle tunnel the Edge sends nothing, so healthy connections would be closed too.

There is however something a live connection must always do: **acknowledge the bytes received**. The operating
system on the other side takes care of it, even when the program has nothing to answer. On Linux and Android
the `TCP_USER_TIMEOUT` option says exactly that: if sent data stays unacknowledged for 20 seconds, close.

```go
unix.SetsockoptInt(int(fd), unix.IPPROTO_TCP,
	unix.TCP_USER_TIMEOUT, int(d.Milliseconds()))
```

Now recovery takes about 45 seconds. The fix is already in the code, but it arrived after version 1.1.0: it
will be in the next one.

The two bugs have the same root. The absence of traffic is not information, unless you've asked a question the
other side is obliged to answer.

## Opening one more door without giving it away

A second entrance to the tunnel is also one more attack surface. The Edge limits it like this:

- It needs the device certificate, and a session **already open** with that same certificate. Anyone arriving
  out of nowhere is closed.
- The check is repeated every 30 seconds. It's the lesson of the
  [stolen certificate]({{< relref "post/opensase-certificato-rubato" >}}): checking only at the door isn't
  enough.
- Each device has at most two connections. The third closes the oldest, so someone reconnecting after a drop
  isn't locked out by their own dead connection.
- The length reader is fuzzed, because it receives bytes from the network.

## What it doesn't cover

- **Networks that inspect TLS or force a proxy.** An appliance doing
  [TLS inspection]({{< relref "post/tls-inspection-forward-proxy" >}}) gets in the middle, and the client
  refuses. There is no weaker fallback, by choice.
- **Hiding.** The name `opensase-wg/1` is visible in the handshake. It serves to get through where only 443 is
  open, not to fool someone who wants to block VPNs.
- **A real Windows PC.** The fallback is tested on Linux and Android; on Windows the test on a real machine is
  still missing.

And one practical condition: whoever runs the installation must publish Edge and Control Plane on port 443.
The Edge's default is 8443, which is blocked in hotels like the others.

## Lab

Why are those two length bytes needed? A few lines of Python show it. Save it as `frames.py`:

```python
import socket
import struct

PACCHETTI = [b"handshake", b"dati-dati-dati", b"keepalive"]


def leggi_esatti(s, n):
    """Legge n byte, anche se TCP li consegna a pezzi."""
    out = b""
    while len(out) < n:
        pezzo = s.recv(n - len(out))
        if not pezzo:
            raise EOFError("connessione chiusa a metà")
        out += pezzo
    return out


def leggi_frame(s):
    (n,) = struct.unpack("!H", leggi_esatti(s, 2))
    if n == 0:
        raise ValueError("frame vuoto")
    return leggi_esatti(s, n)


# 1. No boundaries: three sends, how many messages arrive?
a, b = socket.socketpair()
for p in PACCHETTI:
    a.sendall(p)
print("ingenuo:", b.recv(2048))

# 2. With the length in front, deliberately sending one byte at a time
a, b = socket.socketpair()
flusso = b"".join(struct.pack("!H", len(p)) + p for p in PACCHETTI)
for i in range(len(flusso)):
    a.sendall(flusso[i:i + 1])
print("a frame:", [leggi_frame(b) for _ in PACCHETTI])

# 3. A single byte lost in the length and the stream can't be recovered
a, b = socket.socketpair()
a.sendall(flusso[1:])
a.close()
try:
    while True:
        print("sfasato:", leggi_frame(b))
except (EOFError, ValueError) as e:
    print("sfasato:", e)
```

Run it with `python3 frames.py`:

```text
ingenuo: b'handshakedati-dati-datikeepalive'
a frame: [b'handshake', b'dati-dati-dati', b'keepalive']
sfasato: connessione chiusa a metà
```

In the first case three sends become a single block. In the second the messages come back separated, even when
sending one byte at a time.

The third is the most instructive. A single byte is missing, and the reader interprets `0x0968` as the length:
it waits for 2408 bytes that will never arrive. There's no way to find the right point again, so OpenSASE,
after a read error, throws the connection away and opens another.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> TLS and WireGuard both encrypt. Why not remove one of the two encryptions and save?</summary>
<p>Because they have different jobs. Removing WireGuard's, packets over TCP would follow different rules from
those over UDP: two formats, two ways of managing keys, two ways to get it wrong. Removing TLS, you'd lose the
reason the network lets the connection through, together with the certificate check at the door. The double
work costs a bit of CPU and a few bytes, but keeps WireGuard identical in both cases. For a fallback road it's
a good deal.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The transport fits in two bytes of header. The real work was deciding: when to switch, when to go back, and how
to tell a network that blocks from one that's simply quiet.

Between one transport and the other, however, a few seconds go by in which the tunnel isn't there. Where does
the traffic go at that moment? The [kill switch]({{< relref "post/opensase-kill-switch" >}}) takes care of it, in the next chapter. The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
