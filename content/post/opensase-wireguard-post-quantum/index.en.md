---
title: "Post-quantum WireGuard without touching WireGuard"
description: "Traffic recorded today can be decrypted tomorrow. OpenSASE protects WireGuard tunnels with a key derived from hybrid TLS 1.3: the idea, its limits, and a lab in Go."
slug: "opensase-wireguard-post-quantum"
date: 2026-12-23T12:10:00+01:00
lastmod: 2026-12-23T12:10:00+01:00
categories:
    - Security
    - Networking
    - Cryptography
tags:
    - OpenSASE
    - WireGuard
    - Post-Quantum
    - TLS
keywords:
    - WireGuard post-quantum
    - X25519MLKEM768
    - TLS exporter
    - ML-KEM
    - pre-shared key
image: "cover-en.jpg"
math: true
toc: true
links:
  - title: "OpenSASE ADR-0002"
    description: "The original decision, along with the rejected alternatives."
    website: https://yuky2020.github.io/opensase/adr/0002-client-tunnel-wireguard-pq-psk/
  - title: "RFC 8446, section 7.5"
    description: "TLS 1.3 exporters."
    website: https://www.rfc-editor.org/rfc/rfc8446#section-7.5
  - title: "WireGuard: protocol and cryptography"
    description: "The handshake and the role of the pre-shared key."
    website: https://www.wireguard.com/protocol/
---

## The problem: who is recording today

Someone captures your VPN's encrypted traffic. They cannot read it, but disk space is cheap: they store
it and wait for a quantum computer big enough to break it. That is the "harvest now, decrypt later"
scenario we already looked at when talking about
[post-quantum cryptography]({{< relref "post/crittografia-post-quantum" >}}).

WireGuard is exposed right here. Its handshake agrees on keys using X25519, which Shor's algorithm
could break. For a document that needs to stay confidential for ten years, the problem has already
started.

The obvious fix would be to put a post-quantum algorithm inside WireGuard. OpenSASE does not do that.

## Why not modify WireGuard

The first obstacle is space. WireGuard's handshake initiation message is 148 bytes. An ML-KEM-768
public key alone takes 1,184 bytes:

$$148 + 1184 = 1332 > 1280$$

1,280 bytes is the minimum MTU guaranteed by IPv6. The message would no longer reliably fit in a single
packet, and there goes the simplicity of a two-datagram handshake.

The second obstacle weighs even more: a modified WireGuard is no longer WireGuard. You lose the kernel
module and all the audits done on the original protocol, and you are left maintaining a fork on every
platform.

The most serious alternative was [Rosenpass](https://rosenpass.eu/), a separate, formally analyzed
protocol that feeds post-quantum keys to WireGuard. However, it adds a second daemon on every device.
In the project it stayed as Plan B, ready to be picked up if the chosen path fails a review.

## The door WireGuard leaves open

WireGuard accepts an optional 32-byte **pre-shared key** (PSK) for each peer. It mixes it into the
session key derivation alongside the X25519 outputs. In simplified form:

$$K = \mathrm{KDF}(\text{segreti X25519},\ \text{PSK})$$

To reconstruct $K$, you need both ingredients. If the PSK is secret and comes from a post-quantum key
exchange, breaking X25519 is no longer enough.

So the problem shifts: how do you get the same PSK to both sides, rotating it often, without ever
sending it over the wire?

## The channel was already there

Before opening the tunnel, the client already has to talk to the Edge. It hands over its WireGuard
public key and receives an address and configuration. It does so over TLS 1.3 with a device
certificate, and on that channel OpenSASE accepts only a single key exchange: **X25519MLKEM768**,
which combines the classical curve with ML-KEM.

Both sides therefore already share a hybrid secret. TLS 1.3 provides a clean way to derive more
secrets from it: **exporters**. Client and Edge run the same calculation, each on its own.

```mermaid
sequenceDiagram
    participant C as Client
    participant E as Edge
    C->>E: TLS 1.3, X25519MLKEM768 only
    C->>E: my WireGuard public key
    E->>C: session, epoch, Edge public key
    Note over C,E: each side computes the PSK<br/>with the TLS exporter
    C->>E: WireGuard handshake with the PSK
    Note over C,E: every 10 minutes: new TLS, new PSK
```

The PSK never crosses the network, not even encrypted. In code, the core looks like this:

```go
func Harden(cfg *tls.Config) *tls.Config {
	cfg.MinVersion = tls.VersionTLS13
	cfg.MaxVersion = tls.VersionTLS13
	cfg.CurvePreferences = []tls.CurveID{tls.X25519MLKEM768}
	return cfg
}
```

What matters is what is missing: there is no second entry in the list. A client that does not speak
ML-KEM does not get a weaker tunnel; it gets no tunnel at all. A classical fallback would be
convenient, and it would also be the first thing an attacker targets.

## The details that matter

**The context.** The exporter takes both WireGuard public keys, the session ID, and an epoch number.
Every variable-length field is prefixed with its length. Without that, `ab` + `c` and `a` + `bc`
would produce the exact same byte sequence. This binds a PSK to a single pair of keys in a single
session.

**Rotation.** Every 10 minutes the client opens a *brand-new* TLS connection, never reusing the
previous one. That is deliberate: each epoch starts from a fresh ML-KEM exchange, so compromising one
PSK does not help with the next.

**Lost responses.** The Edge installs the new PSK, but its response gets lost on the way back. Now the
two sides hold different keys and the tunnel would die at the next handshake. To avoid that, the Edge
also accepts a repeated request for the current epoch and recomputes the key on the new connection.
Keep this case in mind: in the next chapter, that exact same kindness applied to certificates turns
into a vulnerability.

## What this does not cover

- **Authentication is still classical.** Certificates use signatures that a quantum computer could
  forge. The attacker would need that computer *during* the connection, though: traffic recorded today
  stays protected.
- **The TLS channel becomes critical.** A bug there compromises the PSK as well. That is the price of
  not having a dedicated protocol.
- **There has been no external audit yet.** If that is your line of work,
  [issue #117](https://github.com/yuky2020/opensase/issues/117) lists where to start.

## Lab

All you need is Go 1.24 or later and the standard library. The program opens two in-memory TLS
sessions, derives the PSK on both sides, and then tries a classical-only client. Save it as `main.go`:

```go
package main

import (
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"fmt"
	"math/big"
	"net"
	"time"
)

const label = "EXPORTER-demo-wg-psk-v1"

// TLS 1.3 only and hybrid key exchange only: no classical fallback.
func harden(c *tls.Config) *tls.Config {
	c.MinVersion = tls.VersionTLS13
	c.CurvePreferences = []tls.CurveID{tls.X25519MLKEM768}
	return c
}

func selfSigned() tls.Certificate {
	key, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	check(err)
	t := &x509.Certificate{SerialNumber: big.NewInt(1), DNSNames: []string{"edge.test"},
		NotAfter: time.Now().Add(time.Hour)}
	der, err := x509.CreateCertificate(rand.Reader, t, t, key.Public(), key)
	check(err)
	return tls.Certificate{Certificate: [][]byte{der}, PrivateKey: key}
}

// session opens a fresh TLS connection and returns the PSK computed by both sides.
func session(server, client *tls.Config, context string) (srv, cli []byte, err error) {
	a, b := net.Pipe()
	defer a.Close()
	defer b.Close()
	s, c := tls.Server(a, server), tls.Client(b, client)
	done := make(chan error, 1)
	go func() { done <- s.Handshake() }()
	if err = c.Handshake(); err != nil {
		return nil, nil, err
	}
	if err = <-done; err != nil {
		return nil, nil, err
	}
	ss, cs := s.ConnectionState(), c.ConnectionState()
	if srv, err = ss.ExportKeyingMaterial(label, []byte(context), 32); err != nil {
		return nil, nil, err
	}
	cli, err = cs.ExportKeyingMaterial(label, []byte(context), 32)
	return srv, cli, err
}

func main() {
	cert := selfSigned()
	pool := x509.NewCertPool()
	leaf, err := x509.ParseCertificate(cert.Certificate[0])
	check(err)
	pool.AddCert(leaf)
	server := harden(&tls.Config{Certificates: []tls.Certificate{cert}, SessionTicketsDisabled: true})
	client := harden(&tls.Config{RootCAs: pool, ServerName: "edge.test"})

	for epoch := 0; epoch < 2; epoch++ {
		srv, cli, err := session(server, client, fmt.Sprintf("chiaveA|chiaveB|sessione-1|%d", epoch))
		check(err)
		fmt.Printf("epoca %d  edge %x…  client %x…  uguali: %v\n",
			epoch, srv[:6], cli[:6], string(srv) == string(cli))
	}

	classic := &tls.Config{RootCAs: pool, ServerName: "edge.test",
		CurvePreferences: []tls.CurveID{tls.X25519}}
	_, _, err = session(server, classic, "x")
	fmt.Println("client solo X25519:", err)
}

func check(err error) {
	if err != nil {
		panic(err)
	}
}
```

Run it with `go run main.go`. The keys change on every run; the rest stays the same:

```text
epoca 0  edge 79d9b0ac9c6c…  client 79d9b0ac9c6c…  uguali: true
epoca 1  edge 63e8ec0f8315…  client 63e8ec0f8315…  uguali: true
client solo X25519: remote error: tls: handshake failure
```

The program prints part of the keys only because they are throwaway test keys. Never do that with real
ones.

Then try two changes:

1. Give the two sides a different context, for example epoch 0 on one side and 1 on the other. The keys
   no longer match, and neither side gets an error.
2. Append `tls.X25519` to the list in `harden`. The classical client now gets in.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> in the first experiment the keys diverge without any error. In a real tunnel, how does anyone notice?</summary>
<p>From the silence. WireGuard does not reply to a message it cannot authenticate: that is a deliberate
design choice that makes it invisible to scanners. With mismatched PSKs, the handshake simply never
completes. From the outside it is indistinguishable from a blocked UDP port or a dead Edge. That is why
the client cannot just sit and wait: it has to check when the last successful handshake happened and,
if too much time passes, start over with a fresh session.</p>
</details>
{{< /rawhtml >}}

## Conclusion

WireGuard stayed untouched. The post-quantum secret comes from a TLS channel that was needed anyway,
and enters through a field the protocol already provided. The idea is useful elsewhere too: before
modifying a solid protocol, look for the spot where it already accepts one more ingredient.

That channel trusts a certificate. What happens if someone copies it? That is the story of the
[next chapter]({{< relref "post/opensase-certificato-rubato" >}}).
