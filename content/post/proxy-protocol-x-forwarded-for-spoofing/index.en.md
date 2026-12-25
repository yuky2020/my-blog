---
title: "X-Forwarded-For and PROXY protocol: who is the client, really?"
description: "Behind a reverse proxy, the client address is just something somebody wrote. How X-Forwarded-For and PROXY protocol are forged to bypass allowlists and rate limits, and how to configure nginx, HAProxy and nftables to trust only the edge."
slug: "proxy-protocol-x-forwarded-for-spoofing"
date: 2026-12-25T09:00:00+02:00
lastmod: 2026-12-25T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - Hardening
    - Firewall
keywords:
    - X-Forwarded-For
    - PROXY protocol
    - reverse proxy
    - set_real_ip_from
    - nginx
    - HAProxy
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 7239 — Forwarded HTTP Extension"
    description: "The standard version of X-Forwarded-For, with a section on header validity and integrity."
    website: https://datatracker.ietf.org/doc/html/rfc7239
  - title: "The PROXY protocol, Versions 1 & 2"
    description: "The HAProxy specification: text and binary formats, and the receiver's obligations."
    website: https://www.haproxy.org/download/1.8/doc/proxy-protocol.txt
  - title: "nginx — Module ngx_http_realip_module"
    description: "Official documentation for set_real_ip_from, real_ip_header and real_ip_recursive."
    website: https://nginx.org/en/docs/http/ngx_http_realip_module.html
  - title: "MDN — X-Forwarded-For"
    description: "How to pick the right address from the list, and when none of them can be trusted."
    website: https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Forwarded-For
---

## Why it matters

Many controls start from a simple question: which address is this request coming from? It drives the
allowlists on `/admin`, [rate limiting]({{< relref "post/rate-limiting-fail2ban-crowdsec" >}}) on the
login page, automatic bans and [SIEM]({{< relref "post/siem-log-correlation" >}}) correlations.

As long as the client connects directly, TCP provides the answer: completing the handshake requires
receiving the return packets, so forging the address of a connection is very hard. With a reverse proxy
or a load balancer in front, however, the server only sees the proxy's address. The client's address
arrives as **text**, inside a header. And anyone can write text.

## How it works

There are two common ways to carry the original address:

- **`X-Forwarded-For`** (XFF) is an HTTP header. Each proxy appends the address of whoever connected to
  it. The standard version is `Forwarded`, defined in RFC 7239.
- **PROXY protocol** works one level down: the proxy sends a line (v1) or a binary block (v2) at the
  start of the TCP connection, before any other data. It therefore also works with TLS passthrough, SMTP
  or databases.

```mermaid
flowchart LR
    A["Client 127.0.0.10<br/>sends XFF: 10.0.0.5"] -->|"normal path"| E["Edge 127.0.0.2"]
    E -->|"XFF: 10.0.0.5, 127.0.0.10"| B["Backend 127.0.0.1"]
    A -->|"direct path<br/>XFF: 10.0.0.5"| B
    B --> D{"Who wrote<br/>the address?"}
    D -->|"the edge"| OK["trustworthy"]
    D -->|"the client"| NO["forgeable"]
```

The XFF list is read from the **right**. If it is $x_1, x_2, \dots, x_k$ and there are $n$ trusted
proxies in front of the backend, each adding one element, the address to use is

$$x_{client} = x_{k-n+1}$$

With a single proxy it is the last element. Everything further left was already there when the client sent
the request. The formula only holds if the backend is reachable **exclusively** through those proxies: on
the direct path no element can be trusted.

## The attack

Here is an nginx configuration that turns up often, usually born to "get the right IPs back in the logs":

```nginx {hl_lines=[3,4]}
server {
    listen 127.0.0.1:8081;
    set_real_ip_from 0.0.0.0/0;          # trusts everyone
    real_ip_header X-Forwarded-For;
    real_ip_recursive on;

    location / { return 200 "ip=$remote_addr peer=$realip_remote_addr\n"; }
    location /admin {
        allow 10.0.0.0/8;                # "internal network only"
        deny all;
        try_files /nope @admin;
    }
    location @admin { return 200 "admin ip=$remote_addr\n"; }
}
```

With `real_ip_recursive on`, nginx walks the list from the right, skipping trusted addresses. Here they
are all trusted, so it gets to the first one, the one chosen by the client. Only try this on systems you
own or are authorized to test:

```bash
curl --interface 127.0.0.10 http://127.0.0.1:8081/admin                                    # 403
curl --interface 127.0.0.10 -H 'X-Forwarded-For: 10.0.0.5' http://127.0.0.1:8081/admin     # admin ip=10.0.0.5
```

Going through the edge does not help: the backend receives `10.0.0.5, 127.0.0.10` and still picks the
first. The same trick defeats rate limiting. In the lab, with a limit of one request per minute per IP,
five consecutive logins return `200 503 503 503 503`; changing XFF on every request returns five `200`s.

PROXY protocol has the same problem. If the port that accepts it is reachable by anyone, you can simply
write the line by hand, or let `curl` do it (since 8.2):

```bash
printf 'PROXY TCP4 10.0.0.5 127.0.0.1 40000 8083\r\nGET / HTTP/1.0\r\n\r\n' | nc 127.0.0.1 8083
curl --haproxy-clientip 10.0.0.5 http://127.0.0.1:8083/
```

There is also a quieter kind of damage: the fake address ends up in the logs. Investigators chase an
innocent party, and an automatic ban can be used to block somebody else.

## The defense

**1. The edge rewrites, it does not append.** The first proxy exposed to the Internet has no reason to
keep the XFF it received. `$proxy_add_x_forwarded_for` appends, `$remote_addr` replaces:

```nginx {hl_lines=[4]}
location / {
    proxy_pass http://127.0.0.1:8082;
    proxy_bind 127.0.0.2;                # only needed in the lab: fixed source for the edge
    proxy_set_header X-Forwarded-For $remote_addr;
}
```

If there is a CDN in front of the edge, the edge must first work out the client using `set_real_ip_from`
restricted to the ranges published by the CDN; otherwise it would forward the CDN's address.

**2. The backend trusts only the edge.** List the exact addresses, not "the whole private network":

```nginx {hl_lines=[3]}
server {
    listen 127.0.0.1:8082;
    set_real_ip_from 127.0.0.2;
    real_ip_header X-Forwarded-For;
    real_ip_recursive on;
    location / { return 200 "ip=$remote_addr peer=$realip_remote_addr\n"; }
}
```

**3. With PROXY protocol, filter the source.** The specification is explicit: the receiver must be
configured to always expect the header, without trying to guess whether it is there, and should accept it
only from trusted proxies. In HAProxy the condition looks like this:

```haproxy {hl_lines=[3]}
frontend app
    bind 127.0.0.1:7001
    tcp-request connection expect-proxy layer4 if { src 127.0.0.2 }
    http-request return status 200 content-type text/plain lf-string "ip=%[src]\n"
```

Any other client sending the header gets a `400`, because for that client those bytes are invalid HTTP.
In nginx, by contrast, `listen ... proxy_protocol` reads the header from **anyone**. `set_real_ip_from`
only decides whether to copy it into `$remote_addr`: the `$proxy_protocol_addr` variable always holds the
declared value, even when it is fake. Do not use it for security decisions.

**4. The firewall closes the direct path.** This is the defense that makes the others hold:

```nft {hl_lines=[8,9]}
table inet backend {
    set edge {
        type ipv4_addr
        elements = { 127.0.0.2 }
    }
    chain input {
        type filter hook input priority filter; policy accept;
        tcp dport 8081-8084 ip saddr != @edge counter reject with tcp reset
        tcp dport 8081-8084 meta nfproto ipv6 counter reject with tcp reset
    }
}
```

The second rule is not redundant: `ip saddr` only covers IPv4, and without it a backend that also listens
on IPv6 would be left exposed.

A trusted address is not enough when it is **shared**. A CDN's ranges serve all of its customers,
including anyone who uses it to reach your backend with a configuration of their own. That case calls for
authenticating the edge, for example with [mTLS]({{< relref "post/mtls-service-to-service" >}}). And an
`/admin` area protected only by source address remains fragile: an IP is a signal, not an identity.

## Lab

On Linux the whole `127.0.0.0/8` network answers locally, so nginx and `curl` are all you need:
`127.0.0.10` is the client, `127.0.0.2` the edge, `127.0.0.1` the backend.

1. Start the servers on ports 8081 and 8082 and, on the edge, a proxy to 8082 that uses
   `$proxy_add_x_forwarded_for`. Send XFF `10.0.0.5` directly and through the edge: which IP does the
   correct backend see?
2. Add `listen 127.0.0.1:8084 proxy_protocol` with `set_real_ip_from 127.0.0.2` and
   `real_ip_header proxy_protocol`. Print `$remote_addr` and `$proxy_protocol_addr` while you forge the
   header.
3. A backend sits behind a CDN and an edge, both of which append. It receives
   `10.0.0.5, 198.51.100.7, 203.0.113.20`. Which one is the client?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li><code>127.0.0.10</code> in both cases. On the direct path the peer is not trusted and the header is
ignored. Through the edge the list is <code>10.0.0.5, 127.0.0.10</code>: nginx starts from the right and
stops at the first untrusted address, which is the real one.</li>
<li><code>$remote_addr</code> is <code>127.0.0.10</code>, while <code>$proxy_protocol_addr</code> is
<code>10.0.0.5</code>: the fake value is still available to the configuration. Without a PROXY header the
connection is closed and the log reports <code>broken header ... while reading PROXY protocol</code>.</li>
<li>There are two trusted proxies and three elements, so the position is 3 − 2 + 1 = 2:
<code>198.51.100.7</code>. The element <code>203.0.113.20</code> is the CDN, added by the edge;
<code>10.0.0.5</code> was written by the client. The result only holds if nobody can bypass the CDN.</li>
</ol>
</details>
{{< /rawhtml >}}

For monitoring, always log two fields: `$remote_addr` and `$realip_remote_addr`, the real TCP peer. A
peer that is not the edge means somebody has found the direct path.

## Conclusion

The client address behind a proxy is a claim, and it is worth as much as whoever makes it. The rules are
few: the edge rewrites the header, the backend trusts specific addresses, the list is read from the right
and the firewall prevents anyone from bypassing the proxy. For a first check, a `curl` with a made-up XFF
is enough: if the fake address shows up in the logs as the client, you have found the problem.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
