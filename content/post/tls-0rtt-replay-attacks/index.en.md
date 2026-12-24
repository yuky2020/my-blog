---
title: "TLS 1.3 0-RTT and replay attacks: speed has a price"
description: "How TLS 1.3 early data works, why 0-RTT data can be replayed by an attacker and how to defend yourself with anti-replay, the Early-Data header and the 425 Too Early response."
slug: "tls-0rtt-replay-attacks"
date: 2026-11-27T09:00:00+02:00
lastmod: 2026-11-27T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - TLS
    - Attacks
    - Hardening
keywords:
    - TLS 1.3
    - 0-RTT
    - early data
    - replay attack
    - 425 Too Early
    - session ticket
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 8446 — TLS 1.3 (sezioni 2.3 e 8)"
    description: "Specification of 0-RTT and anti-replay mechanisms (single-use tickets, ClientHello recording, freshness checking)."
    website: https://www.rfc-editor.org/rfc/rfc8446
  - title: "RFC 8470 — Using Early Data in HTTP"
    description: "The Early-Data header and the 425 Too Early status code for servers behind a TLS intermediary."
    website: https://www.rfc-editor.org/rfc/rfc8470
  - title: "nginx — ngx_http_ssl_module, ssl_early_data"
    description: "Official documentation of the directive and of the $ssl_early_data variable."
    website: https://nginx.org/en/docs/http/ngx_http_ssl_module.html#ssl_early_data
---

TLS 1.3 brought the full handshake down to a single round trip. With **resumption** you can do better: the client sends application data already in its first flight, before the handshake is even finished. That is **0-RTT** (*early data*). The price is a property that the rest of TLS guarantees and this does not: the absence of replay. This article completes the picture of the [TLS deep dive]({{< relref "post/tls-deep-dive" >}}).

## Why it matters

With 0-RTT the client encrypts the request with a key derived from the **PSK** of the previous session, with no contribution from the server. For this reason:

- there is no **forward secrecy** for early data: if the ticket key (STEK) is compromised, recorded 0-RTT traffic can be decrypted;
- there is no **replay protection**: whoever observes the packet can send it again, identical, to the server (or to another node of the same cluster) and the early data will be accepted again.

If the request is `GET /logo.png` nothing happens. If it is `POST /transfer?to=mallory&amount=100` every replay is one more bank transfer.

## How it works

```mermaid
sequenceDiagram
    participant C as Client
    participant A as Attacker (on-path)
    participant S as Server
    C->>S: ClientHello + pre_shared_key + early_data
    C->>S: [0-RTT] POST /transfer (encrypted with PSK)
    A-->>S: identical copy of ClientHello + 0-RTT
    S->>C: ServerHello, Finished
    S-->>A: ServerHello, Finished (ignored)
    Note over S: same ticket accepted twice → two POSTs executed
```

The specification (RFC 8446 §8) provides three server-side countermeasures, all with a cost:

1. **Single-use tickets**: the server remembers tickets already used. It requires state shared among all nodes.
2. **ClientHello recording**: the hash of each ClientHello is recorded within a time window and expired windows are rejected (*freshness check* on `obfuscated_ticket_age`).
3. **Refuse early data** and do a normal 1-RTT handshake.

If the acceptance window is $W$ seconds and the server records $n$ ClientHellos in a Bloom filter of $m$ bits with $k$ hashes, the false positive probability (a legitimate request mistaken for a replay and discarded) is:

$$p \approx \left(1 - e^{-kn/m}\right)^k$$

With $m = 2^{24}$, $k = 4$ and $n = 10^6$ you get $p \approx 0{,}002$. An attacker, though, does not exploit the false positive: they exploit the **uncovered windows**, for example a second load-balancer node that does not share the state.

## The attack

The replay can be reproduced in a lab with `openssl` against a server that accepts early data (only on a test network you control):

```bash
# 1) save the ticket of a normal session
echo | openssl s_client -connect lab.example.test:443 -tls1_3 -sess_out sess.pem

# 2) prepare the request and send early data
printf 'POST /transfer HTTP/1.1\r\nHost: lab.example.test\r\nContent-Length: 0\r\n\r\n' > req.txt
openssl s_client -connect lab.example.test:443 -tls1_3 \
    -sess_in sess.pem -early_data req.txt

# 3) repeat step 2 with the same sess.pem: if the server has no
#    anti-replay, you see "Early data was accepted" and the POST runs again
```

A TLS 1.3 ticket can be reused several times: `openssl` saves only the PSK, so two invocations produce two valid ClientHellos with the same ticket, exactly what an on-path attacker gets by capturing and resending the packet.

## The defence

The rule is: **early data only for idempotent requests**, and the application must be able to tell them apart. With nginx you enable 0-RTT and forward the information to the backend (RFC 8470):

```nginx {hl_lines=[5,9,13,14]}
server {
    listen 443 ssl;
    ssl_protocols TLSv1.3;
    ssl_session_tickets on;
    ssl_early_data on;

    location / {
        proxy_pass http://app;
        proxy_set_header Early-Data $ssl_early_data;
    }

    # backend: reject unsafe requests that arrived in early data
    # with "425 Too Early"; the client repeats them after the handshake
}
```

The backend reads `Early-Data: 1` and for unsafe methods replies `425 Too Early`; a compliant client retries the request *after* the handshake completes, where replay is not possible. For a payment API, or anywhere with side effects, the simplest choice is to leave `ssl_early_data off;` (the default). Other precautions:

- rotate the ticket key often and don't share it between different environments;
- reduce ticket validity (`ssl_session_timeout`) to narrow the window $W$;
- with several nodes, either share the anti-replay state or enable 0-RTT only on one tier (CDN) that answers idempotent requests.

## Lab

1. Start nginx with `ssl_early_data on;` and a backend that logs `POST /transfer` requests with the `Early-Data` header.
2. Run the attack steps above: how many times does the POST appear in the log after two invocations with the same `sess.pem`?
3. Add to the backend the rule "if `Early-Data: 1` and unsafe method → 425" and repeat. What changes? Compute the value of $p$ for $m = 2^{20}$, $k = 3$, $n = 10^5$.

{{< rawhtml >}}
<details><summary>Solution</summary>
<p>Without protection the POST appears twice: nginx keeps no anti-replay state across connections, so the ticket is accepted every time. With the rule on the backend, <code>openssl</code> shows the early data sent but the server answers <code>425 Too Early</code> and no POST is recorded; a browser would repeat it automatically after the handshake. For the calculation: $kn/m = 3\cdot 10^5 / 1048576 \approx 0{,}286$, so $p \approx (1-e^{-0{,}286})^3 \approx (0{,}249)^3 \approx 0{,}015$, i.e. about 1.5% of legitimate requests treated as replays.</p>
</details>
{{< /rawhtml >}}

## Conclusion

0-RTT is an explicit trade-off: you save a round trip and give up replay protection and forward secrecy for that first flight. Use it for idempotent resources, with the `Early-Data` header propagated to the backend and `425` as a safety net. For the other channel protections see [forward secrecy]({{< relref "post/scambio-chiavi-forward-secrecy" >}}) and [HSTS]({{< relref "post/hsts-ssl-stripping" >}}).

[Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
