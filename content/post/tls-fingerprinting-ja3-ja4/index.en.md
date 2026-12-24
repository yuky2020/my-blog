---
title: "TLS fingerprinting with JA3 and JA4: recognising the client without decrypting"
description: "The TLS ClientHello travels in cleartext and reveals which library generated it. How JA3 and JA4 work, why extension randomisation broke JA3, how to imitate a browser and how to use the hashes in Zeek and Suricata to spot malware and encrypted C2."
slug: "tls-fingerprinting-ja3-ja4"
date: 2026-12-10T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - TLS
    - Packet Analysis
    - IDS/IPS
keywords:
    - JA3
    - JA4
    - TLS fingerprinting
    - ClientHello
    - GREASE
    - Zeek
    - Suricata
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 8446 — TLS 1.3"
    description: "TLS 1.3 specification, with the format of the ClientHello message and its extensions."
    website: https://www.rfc-editor.org/rfc/rfc8446
  - title: "RFC 8701 — GREASE per TLS"
    description: "Reserved values inserted at random in the ClientHello to prevent protocol ossification."
    website: https://www.rfc-editor.org/rfc/rfc8701
  - title: "Salesforce JA3"
    description: "Specification and reference implementations of the JA3 fingerprint."
    website: https://github.com/salesforce/ja3
  - title: "FoxIO JA4+"
    description: "The JA4 fingerprint family (TLS, HTTP, SSH...) with technical specification and scripts for Zeek and Wireshark."
    website: https://github.com/FoxIO-LLC/ja4
---

## Why it matters

With TLS 1.3 almost all traffic is encrypted, and with [Encrypted Client Hello]({{< relref "post/encrypted-client-hello" >}}) even the SNI is about to disappear. And yet the first handshake message, the **ClientHello**, still travels in cleartext and contains choices that depend on the TLS library and its configuration: offered suites, extensions, curves, order. Two different programs (Chrome, `curl`, an implant written in Go) produce different ClientHellos even when talking to the same server.

**TLS fingerprinting** turns these fields into a short hash. The advantage for defence is that nothing needs to be decrypted (unlike [TLS inspection]({{< relref "post/tls-inspection-forward-proxy" >}})): a passive sensor such as [Zeek]({{< relref "post/zeek-network-security-monitoring" >}}) or [Suricata]({{< relref "post/ids-ips-suricata" >}}) is enough to flag "this client says it is a browser but has the fingerprint of a Python library".

## How it works

**JA3** concatenates five ClientHello fields, separating values with `-` and fields with `,`, and computes their MD5:

```
SSLVersion,Ciphers,Extensions,EllipticCurves,EllipticCurvePointFormats
771,4865-4866-4867-49195,0-23-65281-10-11-35-16-5-13-18-51-45-43,29-23-24,0
```

GREASE values (RFC 8701, of the form `0x0a0a`, `0x1a1a`...) are discarded before hashing. JA3's limit is **order**: the hash depends on the exact sequence of extensions. Since Chrome 110 the browser shuffles it on every connection. With $k$ extensions the possible sequences are $k!$; for $k = 16$ that is

$$
16! \approx 2{,}1 \times 10^{13}
$$

different JA3 hashes for the exact same browser, and the hash blocklist becomes unusable.

**JA4** solves the problem: it sorts suites and extensions before hashing, and prepends a readable cleartext part.

```
t13d1516h2_8daaf6152771_b186095e22b6
│││ ││││ └ ALPN (h2)       │            └ hash of the sorted extensions + signature algorithms
│││ │││└ number of extensions  └ hash (12 hex of SHA-256) of the sorted suites
│││ ││└ number of suites
││└ SNI present (d) or absent (i)
│└ TLS version (13)
└ protocol: t = TCP, q = QUIC
```

```mermaid
flowchart LR
    C[Client: TLS library] -->|cleartext ClientHello| S[Passive sensor]
    S --> P[Parser: suites, extensions, curves, ALPN]
    P --> J3[JA3: MD5 of the fields in order]
    P --> J4[JA4: sorted fields + readable prefix]
    J3 --> L[(Zeek log / eve.json)]
    J4 --> L
    L --> R[Comparison with baseline or blocklist]
```

## The attack

A fingerprint is not authentication: whoever writes the client controls it. Two real scenarios:

1. **Malware with a TLS library different from the browser's.** A loader written in Go or Python has a stable, recognisable fingerprint shared by all samples: great for detection.
2. **Browser imitation.** Tools such as `utls` (Go) or `curl-impersonate` reproduce byte for byte the ClientHello of Chrome or Firefox, also to get around WAFs that block known libraries.

To see your own fingerprint, just capture a handshake and read the fields with `tshark` (JA4 requires Wireshark 4.2 or later):

```bash
sudo tcpdump -i eth0 -w hello.pcap 'tcp port 443' &
curl -s https://example.org >/dev/null; sleep 1; kill %1

tshark -r hello.pcap -Y 'tls.handshake.type == 1' \
  -T fields -e tls.handshake.extensions_server_name \
            -e tls.handshake.ja3 -e tls.handshake.ja4
```

Repeating with `curl-impersonate-chrome` the JA4 fingerprint changes and gets close to that of a real browser: a practical demonstration that the fingerprint should be treated as a **clue**, not as proof.

## The defence

You collect the hashes and cross them with context: SNI, HTTP User-Agent (if visible), destination ASN. In Zeek, with FoxIO's JA4 package, every `ssl.log` row gets the `ja4` field; then you look for clients that claim to be a browser but have an anomalous fingerprint. In Suricata (7.x with JA3 enabled in `suricata.yaml`: `app-layer.protocols.tls.ja3-fingerprints: yes`) you write a rule on the hash:

```bash {hl_lines=[3,4]}
# /etc/suricata/rules/local.rules
alert tls $HOME_NET any -> $EXTERNAL_NET 443 (msg:"LOCAL Client TLS non-browser da server"; \
    ja3.hash; content:"<HASH_DELLA_LIBRERIA_INTERNA_NON_AMMESSA>"; \
    flowbits:set,tls.nonbrowser; sid:9100301; rev:1;)
```

And a baseline analysis on `ssl.log` to list the rarest hashes per host:

```bash {hl_lines=[2]}
zeek-cut id.orig_h ja4 server_name < ssl.log \
  | sort | uniq -c | sort -n | head -20
```

Practical rules: treat the hash as a **feature** to combine (SNI, frequency, [beaconing]({{< relref "post/netflow-ipfix-flow-analysis" >}})), build the baseline of the organisation's legitimate software before doing allow/deny, use JA4 and not JA3 for modern browsers, and never block on the fingerprint alone: false positives (library updates) are frequent.

## Lab

Exercise: in a lab with two VMs, generate traffic to the same site with `curl`, `python3 -c "import urllib.request..."` and a browser. Capture with `tcpdump`, extract the hashes with `tshark` and answer: (1) how many different JA3s does the browser produce in 10 consecutive connections? (2) And how many JA4s? (3) Which ClientHello field most easily tells `curl` apart from Python?

{{< rawhtml >}}
<details><summary>Solution</summary>

<p>(1) With a recent Chrome, JA3 changes on almost every connection (the extension shuffle is random), so you see up to 10 different hashes over 10 connections; with <code>curl</code>, which does not shuffle, the hash is stable. (2) JA4 stays identical across all connections because suites and extensions are sorted before hashing: that is exactly why JA4 is preferable. (3) Usually the <strong>ALPN</strong> and the number of suites: <code>curl</code> offers <code>h2,http/1.1</code> and many modern suites, while <code>urllib</code> offers no ALPN for HTTP/2 and uses the OpenSSL default list, so the readable JA4 prefix (<code>t13d..h1</code> versus <code>..h2</code>) separates them at a glance.</p>
</details>
{{< /rawhtml >}}

## Conclusion

TLS fingerprinting is one of the few sources of visibility that survive encryption: it is cheap, passive and integrates with Zeek and Suricata. But it is a signature declared by the client, so it can be imitated; extension ordering has already aged JA3, and JA4 is more robust precisely because it normalises what the client can vary at will. Use it as a context signal in a detection pipeline, never as the only blocking criterion.

[Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
