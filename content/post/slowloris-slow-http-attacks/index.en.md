---
title: "Slowloris and slow HTTP: exhausting a server with a few slow connections"
description: "Slowloris, R.U.D.Y. and Slow Read don't saturate bandwidth but the server's connection slots. How they work, why a few hundred sockets are enough and how to defend with timeouts, per-IP limits and reverse proxies in NGINX, Apache and nftables."
slug: "slowloris-slow-http-attacks"
date: 2026-12-09T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - Hardening
    - Firewall
keywords:
    - Slowloris
    - slow HTTP
    - R.U.D.Y.
    - Slow Read
    - DDoS L7
    - client_header_timeout
    - mod_reqtimeout
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 9112 — HTTP/1.1"
    description: "Syntax of HTTP/1.1 messages, including headers, body and persistent connection handling."
    website: https://www.rfc-editor.org/rfc/rfc9112
  - title: "Apache — mod_reqtimeout"
    description: "Minimum timeouts for receiving headers and body, the native defence of Apache httpd."
    website: https://httpd.apache.org/docs/2.4/mod/mod_reqtimeout.html
  - title: "NGINX — ngx_http_core_module"
    description: "The client_header_timeout, client_body_timeout, send_timeout and keepalive_timeout directives."
    website: https://nginx.org/en/docs/http/ngx_http_core_module.html
  - title: "NGINX — ngx_http_limit_conn_module"
    description: "Limiting the number of simultaneous connections per key, for example per IP address."
    website: https://nginx.org/en/docs/http/ngx_http_limit_conn_module.html
---

## Why it matters

Not every DDoS is a flood of packets. **Slow HTTP** attacks consume the scarcest resource of a threaded or process-based web server: **connection slots**. A client that opens a few hundred sockets and keeps them alive by sending very few bytes every now and then can make a server unreachable when, at full bandwidth, it wouldn't even notice such tiny traffic. Every request is formally valid and the classic volumetric counters (see [Anatomy of DDoS]({{< relref "post/ddos-anatomy-and-mitigation" >}})) notice nothing.

It's the low-intensity cousin of [HTTP/2 Rapid Reset]({{< relref "post/http2-rapid-reset" >}}) and of the [SYN flood]({{< relref "post/syn-flood-syn-cookies" >}}): in all cases the attacker exploits a limit on the server's *state*, not the available bandwidth.

## How it works

An HTTP/1.1 server (RFC 9112) reads a request up to the empty line that closes the header section. Until then the connection stays busy and the worker waits. If the server has $N$ slots (threads, processes, or the `worker_connections` limit of an event loop) and each slow connection occupies one for an average time $T$ before the timeout closes it, the attacker must open new connections at a rate

$$
\lambda \gtrsim \frac{N}{T}
$$

to keep all the slots occupied. With $N = 400$ and a server-side timeout of $T = 300\,\text{s}$, about $1{,}3$ connections per second are enough to saturate the pool: a flow of a few bytes per second. The more generous the server timeout, the cheaper the attack; that's why mitigation almost always acts on $T$.

```mermaid
sequenceDiagram
    participant A as Malicious client (hundreds of sockets)
    participant S as Web server (N slots)
    participant U as Legitimate user
    A->>S: opens many connections, incomplete headers
    loop at regular intervals, for each socket
        A->>S: a header fragment (resets the server-side timeout)
        Note over S: the slot stays busy waiting for the rest of the request
    end
    U->>S: new request
    S--xU: no free slot
```

The three classic variants, first described publicly between 2009 and 2011:

- **Slowloris**: HTTP headers sent drip by drip, never reaching the empty line that closes them.
- **R.U.D.Y.** (R-U-Dead-Yet): a `POST` with a very large `Content-Length` and a body sent in tiny fragments.
- **Slow Read**: a complete, valid request, but the client advertises a reduced TCP window and reads the response very slowly, keeping the worker busy writing.

In all cases the server has already allocated the connection state (buffers, thread, request object) before knowing that the client has no intention of cooperating.

## Recognising the attack

The most used tool for checking a server's resistance in the lab is `slowhttptest`, designed explicitly for authorised security testing on your own infrastructure:

```bash
# Slowloris mode: 500 connections, a small header every 10 s, 2 minute test
slowhttptest -c 500 -H -i 10 -r 100 -t GET -u http://lab.example/ -x 24 -p 3 -l 120
```

During the test, on the server you watch the state of the connections:

```bash
ss -tn state established '( sport = :80 )' | wc -l
```

A value rising quickly towards the `worker_connections` limit (or Apache's `MaxRequestWorkers`), with very little traffic in bytes/s as measured by `vnstat` or `iftop`, is the typical signature of a slow HTTP attack: lots of connections, no bandwidth.

## The defence

The common principle is to make **staying slow expensive**: impose a maximum time to complete each phase of the request, not just a total idle timeout.

Apache httpd uses `mod_reqtimeout`, available by default since 2.2.15:

```apache {hl_lines=[2,3]}
<IfModule reqtimeout_module>
    RequestReadTimeout header=20-40,MinRate=500
    RequestReadTimeout body=20,MinRate=500
</IfModule>
```

`header=20-40,MinRate=500` means: a base of 20 seconds to complete the headers, extended up to 40 seconds if the client maintains at least 500 bytes/s of throughput; below that threshold the connection is closed even before the maximum timeout. This defeats exactly the "one header every 10 seconds" trick: either the client transmits at an acceptable minimum rate, or it gets cut off.

In NGINX the equivalent is a combination of tight timeouts and a per-IP connection limit:

```nginx {hl_lines=[4,5,8]}
http {
    limit_conn_zone $binary_remote_addr zone=perip:10m;
    server {
        client_header_timeout 15s;   # maximum time to receive all headers
        client_body_timeout 15s;     # maximum pause between two body reads
        send_timeout 15s;            # maximum pause between two writes to the client

        limit_conn perip 20;         # max 20 simultaneous connections per address
    }
}
```

NGINX reads the whole set of headers into a single buffer before passing the request to the next stage, so it is natively much more resistant to pure Slowloris than Apache in prefork mode; it remains exposed to R.U.D.Y. and Slow Read, though. The body and write timeouts measure the *pause* between two operations, not the total duration: someone sending one byte every 14 seconds respects them. That's why the per-IP connection limit is part of the defence, not an extra.

At network level, a reverse proxy or load balancer in front of the application server absorbs much of the problem: it terminates slow connections with its own aggressive timeouts and forwards only complete requests to the backend. In addition, `nftables` can limit the number of new connections per IP as a first coarse filter, before they even reach the application layer:

```nftables {hl_lines=[4]}
table inet filter {
    chain input {
        type filter hook input priority 0;
        tcp dport 80 ct state new meter lente { ip saddr limit rate over 20/second burst 10 packets } counter drop
    }
}
```

## Lab

Start a small test HTTP server and measure how many connections are needed to fill its workers (for example a container with a not-yet-hardened Apache or NGINX server and low `worker_connections`/`MaxRequestWorkers`, to make the test realistic in the lab). Run `slowhttptest` in Slowloris mode, watch with `ss` how many connections stay open and for how long, then apply the `mod_reqtimeout` or `client_header_timeout` timeouts and repeat the test.

{{< rawhtml >}}
<details><summary>Solution</summary>

<p>Without mitigations, the number of connections that <code>ss</code> shows as established rises to the server's worker limit and stays there for the whole test (up to tens of minutes, if the server's default timeout is high), while traffic in bytes/s stays negligible: the signature of a successful slow HTTP attack. With <code>RequestReadTimeout header=20-40,MinRate=500</code> active, the same connections appear and disappear from the <code>ss</code> list within a few seconds, because the server closes them as soon as the sending rate drops below the configured minimum; the number of established connections at any moment stays low no matter how many the client opens, and the service keeps answering legitimate requests in parallel.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Slowloris and its variants remind us that a server always has two distinct limits: the bandwidth it can receive and the number of connections it can keep waiting. Controls based only on traffic in bytes/s don't see this second category of attack, because the traffic stays minimal by construction. An effective defence shifts the constraint from total idle time to the **minimum rate** required to make progress in each phase of the request, and uses a reverse proxy as a first filter so the application backend isn't exposed to connections that never finish their turn.

[Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
