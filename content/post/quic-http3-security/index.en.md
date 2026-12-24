---
title: "QUIC and HTTP/3: what changes for firewalls, IDS and amplification"
description: "How QUIC works over UDP, why its encrypted handshake blinds traditional controls, how the anti-amplification limit and the Retry token protect against spoofing and how to handle UDP/443 with nginx and nftables."
slug: "quic-http3-security"
date: 2026-11-10T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - TLS
    - Firewall
    - IDS/IPS
keywords:
    - QUIC
    - HTTP/3
    - UDP 443
    - anti-amplification
    - Retry token
    - Connection ID
    - nftables
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 9000 — QUIC: A UDP-Based Multiplexed and Secure Transport"
    description: "The transport specification, with address validation (§8), anti-amplification and Initial padding (§14.1)."
    website: https://www.rfc-editor.org/rfc/rfc9000
  - title: "RFC 9001 — Using TLS to Secure QUIC"
    description: "Integrating TLS 1.3 into QUIC and deriving the Initial keys (§5.2)."
    website: https://www.rfc-editor.org/rfc/rfc9001
  - title: "RFC 9312 — Manageability of the QUIC Transport Protocol"
    description: "What network operators can and cannot observe, including implications for firewalls and monitoring."
    website: https://www.rfc-editor.org/rfc/rfc9312
  - title: "nginx — ngx_http_v3_module"
    description: "Directives for HTTP/3, including quic_retry and listen ... quic."
    website: https://nginx.org/en/docs/http/ngx_http_v3_module.html
---

For twenty years "the web" meant TCP 443. A stateful firewall, a proxy doing [TLS inspection]({{< relref "post/tls-inspection-forward-proxy" >}}) and an IDS reading the SNI all started from that assumption. **QUIC** (RFC 9000) moves HTTP onto UDP, encrypts almost the whole transport and puts the traffic on UDP/443: existing controls do not break with an error, they simply stop seeing.

## Why it matters

Browsers and CDNs already use HTTP/3 by default when the server advertises it with the `Alt-Svc` header. If the network blocks UDP/443 badly, or does not block it at all without having thought about it, the result is one of these three: the traffic bypasses inspection, the browser loses seconds falling back to TCP, or a public QUIC server becomes a reflector for spoofed attacks.

The third case comes from the fact that UDP has no handshake: whoever answers does not know whether the source address is real. QUIC handles it with an explicit limit: until the client is validated, the server cannot send more than three times the bytes it has received (RFC 9000, §8.1). The client must therefore pad the first Initial datagram to at least 1200 bytes (§14.1), and the maximum amplification factor stays:

$$A = \frac{B_{risposta}}{B_{richiesta}} \le 3 \qquad \text{es. } \frac{3600}{1200} = 3$$

For comparison, [NTP monlist amplification]({{< relref "post/ntp-security-nts" >}}) reached hundreds of times. But 3 is not 1: without [anti-spoofing]({{< relref "post/anti-spoofing-bcp38-urpf" >}}) upstream, a QUIC server remains a minor amplifier.

## How it works

```mermaid
sequenceDiagram
    participant C as Client
    participant S as QUIC server
    C->>S: Initial (CRYPTO: ClientHello, padding up to 1200 B)
    alt Retry enabled
        S-->>C: Retry (token bound to the client IP)
        C->>S: Initial (with token)
    end
    S-->>C: Initial (ServerHello) + Handshake (certificate, encrypted)
    C->>S: Handshake (Finished)
    Note over C,S: From here 1-RTT: short header, encrypted payload
    C->>S: HTTP/3 request (QUIC stream)
```

The differences that matter to network defenders:

- **Initial is not secret.** The keys for Initial packets are derived from the Destination Connection ID through a public salt (RFC 9001, §5.2): anyone, an IDS included, can decrypt them and read the ClientHello with its SNI, barring [ECH]({{< relref "post/encrypted-client-hello" >}}).
- **After the handshake, everything else is encrypted:** packet numbers, ACKs, streams. No SYN/FIN/RST flags to observe, hence no reliable state tracking.
- **The Connection ID survives IP changes**: *connection migration* breaks the assumption "one connection = one 5-tuple".
- The server certificate travels in the encrypted handshake, not in plaintext as in TLS 1.2.

## The attack

The first abuse is reconnaissance and amplification: a host that answers Initials from arbitrary sources confirms it speaks QUIC. To measure your own server in a lab (never on other people's systems), capture traffic while a real client opens a connection:

```bash
# terminal 1: capture on the lab server
sudo tcpdump -ni eth0 -w quic.pcap 'udp port 443'

# terminal 2: a full HTTP/3 handshake
curl --http3-only -sI https://lab.example.net/ -o /dev/null

# byte balance per direction
tshark -r quic.pcap -q -z conv,udp
```

With `tshark -r quic.pcap -Y quic.long.packet_type==0 -V` you also see the decrypted Initials, because Wireshark recomputes the keys from the DCID. The same goes for an attacker: there is nothing secret in the first packets from which to extract the SNI. The second surface is a flood of Initials with spoofed sources: each Initial forces the server to perform cryptographic operations and allocate state, an asymmetric CPU cost similar to that of a [SYN flood]({{< relref "post/syn-flood-syn-cookies" >}}).

## The defence

Server side, **Retry** shifts the cost onto the client: the server answers with a token bound to the source IP and allocates no state until it gets it back. The price is one extra RTT, so you enable it under attack or for unknown clients. In nginx:

```nginx {hl_lines=[3,5,6]}
server {
    listen 443 ssl;
    listen 443 quic reuseport;
    http2 on;
    http3 on;
    quic_retry on;
    add_header Alt-Svc 'h3=":443"; ma=86400' always;
    ssl_protocols TLSv1.3;
    ssl_certificate     /etc/ssl/example.com.pem;
    ssl_certificate_key /etc/ssl/example.com.key;
}
```

Network side, the choice is a matter of policy. If TLS inspection is a requirement, block outbound UDP/443: browsers fall back to TCP in moments. If HTTP/3 is accepted, limit it per source and treat it as opaque encrypted traffic:

```bash {hl_lines=[4,10]}
table inet filter {
    chain forward {
        type filter hook forward priority 0; policy drop;
        iifname "lan" udp dport 443 reject with icmpx type port-unreachable comment "policy: solo TCP via proxy"
        ct state established,related accept
    }
    chain input {
        type filter hook input priority 0; policy drop;
        ct state established,related accept
        udp dport 443 ct state new meter quic_flood { ip saddr limit rate over 50/second } drop
        udp dport 443 accept
    }
}
```

The `reject` (instead of `drop`) avoids the timeout: the error arrives at once and the browser can switch to TCP without waiting. The rate limit counts only **new** flows: counting every packet would slow down legitimate downloads. It does not replace Retry, it complements it. For detection, an IDS like [Suricata]({{< relref "post/ids-ips-suricata" >}}) decrypts Initials and can apply rules on the SNI; for the rest you need endpoint visibility, as [Zero Trust]({{< relref "post/zero-trust-architecture" >}}) prescribes.

## Lab

With the nginx server above and a client on the same lab network:

1. Capture an HTTP/3 handshake and compute $A$ between the bytes sent by the server and by the client before validation.
2. Enable `quic_retry on` and repeat: what changes in the packet sequence?
3. Apply the `reject` rule on UDP/443 to the client: how long does the browser take to load the page and over which protocol?

{{< rawhtml >}}
<details><summary>Solution</summary>
<p>1. The client sends a 1200-byte Initial; the server does not exceed 3600 bytes before validation, so $A \le 3$. Real values are usually lower because the certificate is compressed or short.</p>
<p>2. A Retry packet appears after the first Initial, the client repeats the Initial with the token: one extra RTT, but the server has not allocated any state for an unverified IP.</p>
<p>3. With <code>reject</code> the client immediately gets an ICMP port-unreachable and uses HTTP/2 over TCP with almost no delay; with <code>drop</code> it would wait for a timeout. <code>curl -I --http2 https://lab.example.net</code> confirms the protocol.</p>
</details>
{{< /rawhtml >}}

## Conclusion

QUIC is not less secure than TCP+TLS: it has anti-amplification, address validation and mandatory TLS 1.3. It changes where you look. Controls based on TCP state and flags no longer work, inspection has to decide whether to block UDP/443 or accept it as opaque, and the server has to use Retry when it fears spoofing.

**Next in the series:** other encrypted protocols on the perimeter · [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
