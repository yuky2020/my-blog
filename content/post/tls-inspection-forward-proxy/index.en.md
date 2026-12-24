---
title: "TLS inspection: intercepting encrypted traffic without breaking trust"
description: "90% of web traffic is encrypted and an IDS cannot see the payload. How a forward proxy with SSL bump works (peek, splice, bump), the risks of the interception CA and a Squid configuration with exclusions for sensitive categories."
slug: "tls-inspection-forward-proxy"
date: 2026-10-26T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - TLS
    - Firewall
    - Packet Analysis
    - Hardening
keywords:
    - TLS inspection
    - SSL bump
    - Squid
    - forward proxy
    - peek and splice
    - MITM
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 8446 — TLS 1.3"
    description: "The protocol the proxy has to terminate twice, with the server certificate encrypted in the handshake."
    website: https://www.rfc-editor.org/rfc/rfc8446
  - title: "RFC 5280 — X.509 PKI Certificate and CRL Profile"
    description: "Basic constraints, key usage and name constraints, the tools for limiting an interception CA."
    website: https://www.rfc-editor.org/rfc/rfc5280
  - title: "RFC 6066 — TLS Extensions (SNI)"
    description: "The server_name field that lets you decide splice or bump before decryption."
    website: https://www.rfc-editor.org/rfc/rfc6066
  - title: "Squid — SslPeekAndSplice"
    description: "Official documentation of peek, splice and bump in Squid."
    website: https://wiki.squid-cache.org/Features/SslPeekAndSplice
---

An [IDS such as Suricata]({{< relref "post/ids-ips-suricata" >}}) or a [WAF]({{< relref "post/web-application-firewall-owasp-crs" >}}) reads
the payload; but with TLS 1.3 the payload is encrypted and even the server certificate is no longer visible. Malware knows this:
it uses HTTPS for C2 and exfiltration, convinced it is invisible. **TLS inspection** (or SSL bump) is the corporate
countermeasure: a proxy sits in the middle, decrypts, inspects and re-encrypts. It is a real, authorised man-in-the-middle
activity, and as such it has costs and risks that have to be designed for.

## Why it matters

Without inspection you can filter only on IP, [SNI]({{< relref "post/encrypted-client-hello" >}}) and metadata ([Zeek]({{< relref "post/zeek-network-security-monitoring" >}})
makes good use of them). With inspection you see URLs, headers, downloaded files (antivirus, sandbox) and DLP requests. But the proxy
becomes a hugely valuable target: its CA, if stolen, allows interception of the **whole** company. Add
the performance cost: two handshakes and two encryptions for every connection. With ECDHE handshakes (see
[TLS deep dive]({{< relref "post/tls-deep-dive" >}})) the cost is dominated by elliptic curve operations; capacity
is estimated as

$$N_{max} \approx \frac{C_{cpu}\cdot n_{core}}{t_{hs}+ B/\,r_{aead}}$$

where $t_{hs}$ is the handshake time per connection, $B$ the bytes transferred and $r_{aead}$ the AEAD throughput per core.

## How it works

The client is configured to trust an internal CA. The proxy generates on the fly a certificate for the requested site,
signed by that CA, and opens a second TLS session to the real server.

```mermaid
sequenceDiagram
    participant C as Client
    participant P as Proxy (internal CA)
    participant S as Server
    C->>P: CONNECT example.org:443
    C->>P: ClientHello (SNI = example.org)
    P->>S: ClientHello (peek)
    S-->>P: ServerHello, Certificate
    P->>P: generates example.org cert signed by internal CA
    P-->>C: ServerHello, forged cert
    Note over C,P: TLS session 1
    P->>S: TLS session 2 (cert verified by proxy)
    C->>P: GET /file (cleartext inside the proxy)
    P->>S: GET /file
```

Squid decides per connection among three actions: **peek** (reads the ClientHello/ServerHello without deciding), **splice**
(opaque tunnel, no decryption) and **bump** (intercepts). The correct order is peek at step 1, then splice or bump
based on SNI and category.

## The attack

Inspection also has an offensive side: it is what `mitmproxy` does in a pentest and what malware with local
privileges does by installing a CA in the trust store. On a test host:

```bash
# lab CA and transparent proxy
openssl req -x509 -newkey rsa:3072 -nodes -days 365 -subj "/CN=Lab Interception CA" \
  -keyout ca.key -out ca.crt
mitmproxy --mode regular --set confdir=./conf -p 8080
curl --proxy http://127.0.0.1:8080 --cacert ca.crt https://example.org/
```

Without `--cacert` the client refuses: `curl: (60) SSL certificate problem: unable to get local issuer certificate`.
It proves that trust comes from the CA, not from the proxy. A badly done inspection has three weak points: (1) a CA
with an unprotected key and no constraints, (2) a proxy that accepts invalid server certificates and "launders" them with its
own valid cert, (3) application pinning (mobile apps, Git clients) that breaks and pushes people to switch off verification.

## The defence

The defence is shrinking the blast radius: a dedicated CA with constraints, key in an HSM or at least in a 0400 file, bump only
where needed, splice for sensitive categories (banking, health, privacy) and *strict* verification of the real certificate.

```text {hl_lines=[3,4,10,11,14]}
http_port 3128 ssl-bump generate-host-certificates=on dynamic_cert_mem_cache_size=16MB \
    tls-cert=/etc/squid/ca/ca.crt tls-key=/etc/squid/ca/ca.key
tls_outgoing_options min-version=1.2
sslproxy_cert_error deny all

acl step1 at_step SslBump1
acl nobump_sni ssl::server_name .bank.example .salute.example .gov.example
acl nobump_cat dstdomain "/etc/squid/nobump.txt"

ssl_bump peek step1
ssl_bump splice nobump_sni
ssl_bump splice nobump_cat
ssl_bump stare all
ssl_bump bump all
```

The highlighted lines: `sslproxy_cert_error deny all` makes Squid's default behaviour explicit, that is
rejecting errors from the real server (expired certificate, wrong hostname). The danger is `allow all`, often added
"to make a site work"; `peek` then `splice` lets you decide on the SNI without decrypting; `bump all` intercepts
the rest. The CA should be created with `basicConstraints=CA:TRUE,pathlen:0` and, if possible, with `nameConstraints` (RFC 5280).
Careful: this CA has to sign certificates for external sites, so you cannot limit it to company domains only; you use
`excludedSubtrees` to forbid it the domains that must never be intercepted. For clients there remain:

- distribution of the CA through GPO/MDM, never installed by hand;
- an internal policy and notice to employees (a legal obligation in the EU for data processing);
- proxy logs sent to the [SIEM]({{< relref "post/siem-log-correlation" >}}) with a hash of the request, not the content;
- ECH makes peeking at the SNI ineffective: you need to decide on IP/category or disable ECH through internal DNS.

## Lab

With a Squid container, a Linux client and a test site:

1. Generate the CA and configure Squid with `ssl_bump bump all`; install `ca.crt` on the client and download a file with `curl`. Which issuer does `openssl s_client -connect example.org:443 -proxy 127.0.0.1:3128` see?
2. Add `ssl_bump splice` for `.bank.example`: what changes in the issuer for that domain?
3. Serve an expired certificate from the test site with `bump all` and `sslproxy_cert_error allow all`: what does the client see? And with `deny all`?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li>The issuer is <code>CN=Lab Interception CA</code>: the certificate seen by the client is forged by the proxy.</li>
<li>With splice the proxy does not decrypt and the issuer goes back to the real one (for example Let's Encrypt): no inspection, but also no broken pinning.</li>
<li>With <code>allow all</code> the proxy accepts the expired certificate and the client sees it as valid: this is the typical vulnerability. With <code>deny all</code>, or without the directive, the client gets an error page generated by Squid.</li>
</ol>
</details>
{{< /rawhtml >}}

## Conclusion

TLS inspection gives back visibility, but moves trust onto a CA that must be protected like a domain key.
Practical rules: selective bump, splice on sensitive categories, strict verification of real certificates, a constrained
and monitored CA. Where possible, prefer [mTLS and workload identity]({{< relref "post/mtls-service-to-service" >}})
to intercepting proxies: less magic, more explicit trust.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
