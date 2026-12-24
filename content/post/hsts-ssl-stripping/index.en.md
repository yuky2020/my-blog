---
title: "SSL stripping and HSTS: preventing the downgrade from HTTPS to HTTP"
description: "How a man-in-the-middle attacker downgrades HTTPS connections to HTTP before TLS starts, why HSTS and the preload list close the first-visit window, and how to configure them on nginx."
slug: "hsts-ssl-stripping"
date: 2026-11-09T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - TLS
    - Attacks
    - Hardening
keywords:
    - HSTS
    - SSL stripping
    - HTTPS downgrade
    - preload list
    - Strict-Transport-Security
    - bettercap
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 6797 — HTTP Strict Transport Security (HSTS)"
    description: The HSTS specification, with the threat model and user agent behaviour.
    website: https://www.rfc-editor.org/rfc/rfc6797
  - title: "MDN — Strict-Transport-Security"
    description: Reference for the header and the max-age, includeSubDomains and preload directives.
    website: https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Strict-Transport-Security
  - title: "HSTS Preload List"
    description: Requirements and submission of a domain to the browsers' preload list.
    website: https://hstspreload.org/
  - title: "bettercap"
    description: The MITM framework used in the lab, with HTTP proxy and arp.spoof module.
    website: https://www.bettercap.org/
---

TLS does a very good job of protecting a connection that is already TLS. The problem is the moment before: the user types `example.com`, the browser tries `http://` and only after a redirect moves to HTTPS. That first exchange is in the clear, and whoever controls it can make sure the redirect never arrives. This is **SSL stripping**, and it breaks no cryptography: it goes around it.

## Why it matters

A perfect certificate, a modern cipher suite and [TLS 1.3]({{< relref "post/tls-deep-dive" >}}) are no use if the client never starts the handshake. On the same hotspot or office network, or after [ARP spoofing]({{< relref "post/layer2-attacks-arp-spoofing" >}}), the attacker sees the first HTTP request, talks to the real server over HTTPS and serves the victim an `http://` version of the site. The victim sees no certificate error, because there's no certificate to validate: only the padlock is missing from the address bar.

The exposure window of a browser that already knows the site is, however, limited by HSTS. If $t_0$ is the last valid HTTPS visit and $m$ the `max-age` value, the browser refuses HTTP until:

$$t_{fine} = t_0 + m \qquad m = 31536000\ \text{s} = 365\ \text{giorni}$$

Every visit renews $t_0$: a regular user is never exposed again. Only the **first access** remains uncovered (*trust on first use*), which the preload list removes.

## How it works

```mermaid
sequenceDiagram
    participant V as Victim
    participant M as Attacker (MITM)
    participant S as Real server
    V->>M: GET http://example.com/
    M->>S: GET https://example.com/ (TLS)
    S-->>M: 200 + page (with https:// links)
    M-->>V: 200 + rewritten page (http:// links)
    V->>M: POST http://example.com/login (password in clear text)
    M->>S: POST https://example.com/login
    Note over V,M: No TLS handshake on the victim side
```

With HSTS the server replies, always over HTTPS, with `Strict-Transport-Security: max-age=31536000; includeSubDomains; preload`. From then on the user agent internally rewrites every `http://example.com` to `https://` before touching the network, and blocks click-throughs on certificate errors (RFC 6797, §8.4–8.5). A 301 redirect is not enough: it's a plaintext response, so it can be tampered with.

## The attack

In an isolated lab, `bettercap` combines ARP spoofing with a stripping HTTP proxy:

```bash
sudo bettercap -iface eth0
> net.probe on
> set arp.spoof.targets 10.0.0.20
> set arp.spoof.fullduplex true
> arp.spoof on
> set http.proxy.sslstrip true
> http.proxy on
> set net.sniff.local true
> net.sniff on
```

To check what the victim actually receives, just look at the headers of the intermediate response:

```bash
curl -sI http://example.com/ | grep -iE 'location|strict-transport'
```

If `Location:` points to `https://` then the redirect can still be tampered with; if there is no `Strict-Transport-Security` on the HTTPS site, the browser has nothing to remember. More advanced attackers register lookalike domains (`wwww.example.com`) to get around HSTS on uncovered hosts: that's the reason for `includeSubDomains`.

## The defence

On nginx the header must be sent only over HTTPS and with `always`, so it's present on error responses too. The port 80 listener only does the redirect:

```nginx {hl_lines=[11,12]}
server {
    listen 80;
    server_name example.com www.example.com;
    return 301 https://example.com$request_uri;
}

server {
    listen 443 ssl;
    http2 on;
    server_name example.com;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_certificate     /etc/ssl/example.com.pem;
    ssl_certificate_key /etc/ssl/example.com.key;
}
```

A safe rollout procedure, because `includeSubDomains` breaks every subdomain that is still HTTP only:

1. start with `max-age=300` and check that all subdomains serve HTTPS;
2. go up to a day, a week, a month, and finally 31536000;
3. add `preload` and submit the domain on hstspreload.org (it requires `max-age` ≥ 1 year and `includeSubDomains`).

Careful: removal from the preload list takes months, so it's not a reversible experiment. On the network side, [DHCP snooping and DAI]({{< relref "post/dhcp-snooping-dynamic-arp-inspection" >}}) deny the attacker the MITM position in the first place, and [end-to-end TLS with HSTS]({{< relref "post/zero-trust-architecture" >}}) fits a model where the network is not trusted.

## Lab

In the lab with the nginx server above and the victim on `10.0.0.20`:

1. Without HSTS, start the attack with bettercap and visit the site: look at the `http://` links and the credentials in `net.sniff`.
2. Enable the header, visit the site once over HTTPS, then retry the attack by typing `example.com`.
3. Use `curl -sI https://example.com/` to check the header, then ask yourself: what happens to a second browser, never used before, on that network?

{{< rawhtml >}}
<details><summary>Solution</summary>
<p>1. The proxy rewrites the links and the victim sends the password over HTTP; <code>net.sniff</code> shows it in the clear.</p>
<p>2. The browser that has already seen the header turns the request into HTTPS before sending it: bettercap no longer sees an HTTP request to modify. If the attacker forces a fake certificate, the browser blocks navigation with no bypass option.</p>
<p>3. The second browser has not stored anything yet (<em>TOFU</em>): the first access is still attackable. Only the preload list closes it, by embedding the domain in the browser itself.</p>
</details>
{{< /rawhtml >}}

## Conclusion

SSL stripping exploits the weakest point of HTTPS: the choice to use it. HSTS moves that choice from the plaintext channel into the browser, and the preload list moves it into the browser's code, before even the first access. It costs one header and a gradual rollout.

**Next in the series:** more transport layer attacks · [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
