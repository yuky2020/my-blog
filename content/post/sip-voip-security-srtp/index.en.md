---
title: "SIP and VoIP security: digest, toll fraud and SRTP"
description: "How SIP servers are attacked (enumeration, digest brute force, toll fraud, INVITE floods) and how to defend them with TLS, SRTP, rate limiting and policy in Kamailio and nftables, with lab and solution."
slug: "sip-voip-security-srtp"
date: 2026-12-18T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - TLS
    - Attacks
    - Hardening
    - Linux
keywords:
    - SIP
    - VoIP
    - SRTP
    - toll fraud
    - digest authentication
    - Kamailio
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 3261 — SIP: Session Initiation Protocol"
    description: "The SIP standard, including digest authentication and SIPS."
    website: https://www.rfc-editor.org/rfc/rfc3261
  - title: "RFC 3711 — The Secure Real-time Transport Protocol (SRTP)"
    description: "Encryption, authentication and replay protection of the media stream."
    website: https://www.rfc-editor.org/rfc/rfc3711
  - title: "RFC 5763 — Framework for Establishing an SRTP Security Context Using DTLS"
    description: "DTLS-SRTP, key exchange bound to the certificate and the fingerprint in SDP."
    website: https://www.rfc-editor.org/rfc/rfc5763
  - title: "RFC 8760 — SIP Digest Access Authentication: SHA-256 e SHA-512/256"
    description: "Update of SIP digest with algorithms other than MD5."
    website: https://www.rfc-editor.org/rfc/rfc8760
---

## Why it matters

A VoIP PBX exposed on the Internet is one of the most profitable targets: a compromised PBX isn't only for spying, it's for **making paid calls at the victim's expense**. *Toll fraud* towards premium or international numbers can generate thousands of euros in a few hours, typically at the weekend, when nobody is watching the CDRs. Unlike with a web app, here the attacker isn't looking for a vulnerability: an extension with a weak password is enough.

SIP (RFC 3261) is a text protocol in HTTP style, born for flexibility and not for security. This article looks at signalling and media, and sits alongside the discussion on [rate limiting]({{< relref "post/rate-limiting-fail2ban-crowdsec" >}}) and [TLS]({{< relref "post/tls-deep-dive" >}}).

## How it works

Signalling (SIP, UDP/TCP 5060, TLS 5061) negotiates the session; media (RTP, dynamic UDP ports) carries the voice. The two parties describe themselves with SDP inside the INVITE.

```mermaid
sequenceDiagram
    participant A as Phone
    participant P as Proxy/Registrar
    participant B as Callee
    A->>P: REGISTER
    P->>A: 401 Unauthorized (nonce)
    A->>P: REGISTER (digest response)
    P->>A: 200 OK
    A->>P: INVITE (SDP)
    P->>B: INVITE
    B->>P: 200 OK (SDP)
    P->>A: 200 OK
    A-->>B: RTP (direct media)
```

Authentication is a challenge-response **digest**: the server sends a `nonce`, the client replies with

$$\text{response} = H\big(H(\text{user}:\text{realm}:\text{pass}) : \text{nonce} : H(\text{method}:\text{uri})\big)$$

With $H = \text{MD5}$ (the historical default) anyone sniffing a REGISTER gets everything needed for an **offline** attack on the password. If the password has $E$ bits of entropy and the attacker tries $r$ guesses/s, the average time is $T \approx 2^{E-1}/r$: with a GPU doing billions of MD5/s, an 8-character lowercase password ($E \approx 37.6$) falls in a few seconds.

## The attack

The typical flow: discovery, extension enumeration, brute force, paid call. With SIPVicious:

```bash
# 1. discover SIP servers on the network
svmap 192.0.2.0/24 -p 5060-5062

# 2. enumerate extensions (different 401/403/404 responses reveal existence)
svwar -e100-199 -m REGISTER 192.0.2.10

# 3. brute force the password of the extension found
svcrack -u 105 -d passwords.txt 192.0.2.10

# 4. capture a REGISTER to crack offline
tcpdump -ni eth0 -w sip.pcap udp port 5060
```

Once the extension is obtained, the attacker registers a softphone and fires off INVITEs to premium numbers. Other frequent attacks: **INVITE flood** (exhausting the proxy and the lines), **registration hijacking** (a REGISTER that overwrites the contact) and **eavesdropping** on cleartext RTP, which Wireshark (*Telephony → RTP → Play Streams*) lets you listen to directly.

The systematic weak spot is the difference in responses: if the server answers `404` for a nonexistent extension and `401` for an existing one, enumeration is free.

## The defence

Four layers: don't expose, authenticate well, encrypt, limit. First of all the firewall: cleartext SIP only from known trunks, SIP over TLS open to clients with a limit on new connections per address. The firewall cannot tell REGISTERs apart: the proxy limits those.

```bash {hl_lines=[8,9]}
table inet voip {
  set trunk { type ipv4_addr; flags interval; elements = { 198.51.100.0/28 } }
  set sip_flood { type ipv4_addr; flags dynamic; size 65535; }
  chain input {
    type filter hook input priority 0; policy drop;
    ct state established,related accept
    iif "lo" accept
    udp dport 5060 ip saddr @trunk accept
    tcp dport 5061 ct state new add @sip_flood { ip saddr limit rate over 5/second } drop
    tcp dport 5061 accept
    udp dport 10000-20000 accept
  }
}
```

Then the proxy. Kamailio with `pike` against floods and a uniform anti-enumeration response. The temporary ban with `htable` and mandatory TLS for clients are added separately and are not shown here:

```cfg {hl_lines=[3,5,6]}
request_route {
    if (!is_method("REGISTER|INVITE|ACK|BYE|CANCEL")) { sl_send_reply("405", "Method Not Allowed"); exit; }
    if (!pike_check_req()) { xlog("L_WARN", "flood da $si\n"); exit; }
    if (is_method("REGISTER|INVITE")) {
        if (!auth_check("$fd", "subscriber", "1")) {
            auth_challenge("$fd", "1");   # always 401, never 404 for a nonexistent user
            exit;
        }
    }
    if (is_method("INVITE") && !($rU =~ "^\+?[0-9]{3,15}$")) { sl_send_reply("484", "Address Incomplete"); exit; }
}
```

On the media side, **SRTP** (RFC 3711) encrypts with AES and authenticates with truncated HMAC-SHA1. Keys must not travel in clear: with SDES (RFC 4568) the key sits in the SDP (`a=crypto:`), so it **must be protected with SIP over TLS**; with **DTLS-SRTP** (RFC 5763) the key comes out of a DTLS handshake on the media channel, and it's WebRTC's choice. Other rules: long, generated passwords (at least 16 characters), SHA-256 digest where the phones support it (RFC 8760), blocking unnecessary premium prefixes, a spending limit and CDR alerts by hour and destination, and an SBC (*Session Border Controller*) at the perimeter. Scan detection integrates nicely into [fail2ban/CrowdSec]({{< relref "post/rate-limiting-fail2ban-crowdsec" >}}) with Kamailio's logs.

## Lab

In an isolated lab (containerlab with two nodes, one Kamailio and one attacker) run `svwar` against the proxy before and after the configuration above.

1. Why is the `404` on a nonexistent extension a problem even with strong passwords?
2. A 10-character alphanumeric password ($62^{10}$ combinations) is cracked offline at $10^{10}$ MD5/s. How long does it take on average?
3. SDES over SIP on cleartext UDP: does SRTP protect the media?

{{< rawhtml >}}
<details><summary>Solution</summary>
<p><strong>1.</strong> It lets you build the list of valid users, reducing the brute force to a single axis and making phishing and targeted attacks easier. With a uniform response (always <code>401</code>) the attacker can't tell the difference.</p>
<p><strong>2.</strong> $T \approx 62^{10}/2/10^{10} \approx 4.2\times 10^{7}$ s, about 1.3 years with a single GPU: but with a hundred, five days are enough. With 16 random characters you go to tens of billions of years.</p>
<p><strong>3.</strong> No: the SRTP key travels in the SDP, so whoever sniffs the signalling gets it and decrypts the media. SDES requires TLS; otherwise you need DTLS-SRTP.</p>
</details>
{{< /rawhtml >}}

## Conclusion

VoIP combines two classic problems: a textual, verbose control protocol that is easy to enumerate, and a real-time media stream that must be encrypted end to end with properly managed keys. The effective defences are few and common sense: don't expose SIP to everyone, uniform responses, TLS + SRTP (or DTLS-SRTP), rate limiting and cost monitoring. Whoever neglects CDR monitoring finds out about the intrusion from the bill.

**Next in the series:** [IKEv2 and IPsec hardening]({{< relref "post/ikev2-ipsec-hardening-strongswan" >}}) · [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
