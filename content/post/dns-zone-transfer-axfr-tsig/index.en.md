---
title: "DNS zone transfers: locking down AXFR with TSIG and TLS"
description: "An AXFR left open hands over the complete inventory of your hosts in a single query. How zone transfer works, why the secondary is often the weak link and how to protect it with TSIG and XoT."
slug: "dns-zone-transfer-axfr-tsig"
date: 2026-12-24T09:00:00+02:00
lastmod: 2026-12-24T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - DNS Security
    - Attacks
    - Hardening
keywords:
    - AXFR
    - IXFR
    - TSIG
    - zone transfer
    - XoT
    - BIND
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 5936 — DNS Zone Transfer Protocol (AXFR)"
    description: "The AXFR specification: response format, SOA at the start and end, transport over TCP."
    website: https://www.rfc-editor.org/rfc/rfc5936.html
  - title: "RFC 8945 — Secret Key Transaction Authentication for DNS (TSIG)"
    description: "HMAC signing of DNS messages with a shared key, time window and error codes."
    website: https://www.rfc-editor.org/rfc/rfc8945.html
  - title: "RFC 9103 — DNS Zone Transfer over TLS"
    description: "XoT: encrypted zone transfers, with server authentication and client authorization."
    website: https://www.rfc-editor.org/info/rfc9103/
  - title: "BIND 9 — Security Configurations"
    description: "The official BIND documentation on ACLs, TSIG and keys."
    website: https://bind9.readthedocs.io/en/v9.20.30/chapter7.html
---

## Why it matters

A DNS zone is public one name at a time: anyone who knows `www.example.test` can ask for its address,
but cannot ask "give me everything". The **zone transfer** is the exception: it exists to copy
the whole zone from the primary server to the secondaries. If it answers anyone, a single query returns
the complete inventory: the VPN, the old Jenkins never switched off, the staging database with its
private address.

It is not a compromise, but it shortens reconnaissance, the first phase of the
[Cyber Kill Chain]({{< relref "post/cyber-kill-chain-network-defense" >}}): no brute forcing
names, no blind [scans]({{< relref "post/port-scanning-nmap-detection" >}}), just a
TCP connection that looks perfectly regular. Then there is the opposite risk: if the secondary does not authenticate the
primary, someone on the path can hand it a *fake* zone, which will be served as authentic.

## How it works

The secondary follows the serial number in the SOA record. When the primary changes the zone it sends a
**NOTIFY**; the secondary compares the serial and, if it is newer, asks for the whole zone (**AXFR**) or
just the differences (**IXFR**). AXFR travels over TCP and the response begins and ends with the same
SOA record, which marks the end of the transfer.

```mermaid
sequenceDiagram
    participant P as Primary ns1
    participant S as Secondary ns2
    participant A as Attacker
    P->>S: NOTIFY example.test
    S->>P: SOA query
    P-->>S: SOA serial 2026122401
    S->>P: AXFR signed with TSIG
    P-->>S: SOA, all records, SOA
    A->>P: AXFR without a key
    P-->>A: refused
    A->>S: AXFR without a key
    S-->>A: full zone, if the secondary has no ACL
```

**TSIG** (RFC 8945) authenticates these messages with a shared key. Simplifying, to every
message $m$ a record is added with

$$MAC = \text{HMAC-SHA256}(K,\ m \parallel \text{nome chiave} \parallel \text{algoritmo} \parallel t \parallel \text{fudge})$$

and the recipient accepts only if the MAC matches and its own clock satisfies
$|t_{locale} - t| \le \text{fudge}$. The recommended value is 300 seconds: it limits replay, but makes
[NTP]({{< relref "post/ntp-security-nts" >}}) a dependency of DNS. Like every
[HMAC]({{< relref "post/hmac-autenticazione-messaggi" >}}), TSIG guarantees integrity and origin,
**not** confidentiality: the zone still travels in cleartext.

## The attack

You list the zone's name servers and try AXFR on **each one**, not just the first. Use these
commands only on your own zones or with permission:

```bash
ZONA=example.test
for ns in $(dig +short NS "$ZONA"); do
    echo "== $ns"
    dig @"$ns" "$ZONA" AXFR +noall +answer +time=3 +tries=1
done
```

Against a BIND 9.18 without the `allow-transfer` directive, in the lab for this article the response
was:

```text {hl_lines=[4,5]}
example.test.             300 IN SOA ns1.example.test. hostmaster.example.test. 2026122401 ...
example.test.             300 IN NS  ns1.example.test.
example.test.             300 IN NS  ns2.example.test.
db-staging.example.test.  300 IN A   10.20.0.15
jenkins-old.example.test. 300 IN A   192.0.2.44
ns1.example.test.         300 IN A   192.0.2.53
...
;; XFR size: 10 records (messages 1, bytes 315)
```

The default is the trap: BIND 9.18 transfers to anyone unless told otherwise, while the
documentation of newer branches says outbound transfers are disabled until
`allow-transfer` is set. Always declaring it removes the doubt.

The most common mistake is a different one: the primary is closed, the **secondary** is not. It has the same data, answers
the same query, and is often run by another team or an external provider.

## The defence

Generate one key **for each pair of servers**, so revoking one does not touch the others:

```bash
umask 077
tsig-keygen -a hmac-sha256 xfr-ns1-ns2 > xfr-ns1-ns2.key   # then on both, over a secure channel
```

On the primary you authorize the key, not the IP address:

```conf {hl_lines=[6,8]}
include "/etc/bind/xfr-ns1-ns2.key";

zone "example.test" {
    type primary;
    file "/etc/bind/db.example.test";
    allow-transfer { key xfr-ns1-ns2; };
    notify explicit;
    also-notify { 198.51.100.53 key xfr-ns1-ns2; };
};
```

On the secondary the key signs the requests, and the zone does not go out to anyone else:

```conf {hl_lines=[6,7]}
include "/etc/bind/xfr-ns1-ns2.key";

zone "example.test" {
    type secondary;
    file "/var/cache/bind/db.example.test";
    primaries { 192.0.2.53 key xfr-ns1-ns2; };
    allow-transfer { none; };
};
```

Watch out for `allow-transfer { 198.51.100.53; key xfr-ns1-ns2; };`: the elements are **ORed**, so
the IP alone is enough and the key becomes optional.

For confidentiality you need **XoT** (RFC 9103), transfer over TLS, available in BIND since 9.18.
On the primary you accept the transfer only over that transport:

```conf {hl_lines=[8,14]}
tls xot {
    cert-file "/etc/bind/ns1.crt";
    key-file "/etc/bind/ns1.key";
    protocols { TLSv1.3; };
};

options {
    listen-on port 853 tls xot { 192.0.2.53; };
    listen-on port 53 { 192.0.2.53; };
};

zone "example.test" {
    type primary;
    allow-transfer port 853 transport tls { key xfr-ns1-ns2; };
    file "/etc/bind/db.example.test";
};
```

On the secondary you add `tls` to the `primaries` line, pointing to a block with `ca-file` and
`remote-hostname`: without these the channel is encrypted but the server is not verified.

Finally, two limits worth knowing. Blocking TCP/53 on the firewall is **not** a defence: it breaks DNS
answers too large for UDP. And a closed AXFR does not make names secret: they are also revealed by
[Certificate Transparency]({{< relref "post/certificate-transparency" >}}) logs and, with
[DNSSEC]({{< relref "post/dns-security-dnssec-doh" >}}), by the chain of NSEC records. Internal names
belong in an internal zone, not the public one.

## Lab

With two instances of BIND 9.18 (two different ports on `127.0.0.1` are enough):

1. Start the primary without `allow-transfer` and run an AXFR with `dig`. Then add the key and
   repeat without a key, with a key with the same name but a different secret, and with the right one.
2. Configure the secondary with the key but **without** `allow-transfer`. The primary is closed: is the zone
   safe?
3. Restrict the primary to `transport tls` and try the right key on the cleartext port.

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li>Without the directive the zone comes out in full. With the key configured, the anonymous request gets
<code>Transfer failed</code> and the log shows <code>zone transfer 'example.test/AXFR/IN' denied</code>.
With the wrong secret <code>dig -k</code> shows <code>BADSIG</code> and the log
<code>tsig verify failure (BADSIG)</code>. With the right one the transfer succeeds and at the end you see
the TSIG record with <code>NOERROR</code>.</li>
<li>No. <code>dig @127.0.0.1 -p 5302 example.test AXFR</code> against the secondary returns all the
records, without a key. With <code>allow-transfer { none; };</code> the transfer fails, while
normal queries keep working.</li>
<li>The transfer is denied even though the signature is valid: the rule requires TLS transport. With
<code>dig +tls -p 853 -k xfr-ns1-ns2.key</code> it succeeds. <code>dig +tls</code> on its own however does not verify
the certificate: for that you need <code>+tls-ca</code> and <code>+tls-hostname</code>.</li>
</ol>
</details>
{{< /rawhtml >}}

The two log messages from point 1 are also the signal to bring into the
[SIEM]({{< relref "post/siem-log-correlation" >}}): an AXFR denied from an address that is not a
secondary is almost always someone looking at your network.

## Conclusion

Zone transfer is a legitimate feature with an authorization that is too often implicit. The
recipe is short: explicit `allow-transfer` on **all** servers, one TSIG key per pair, XoT where
the path is not trusted, and a periodic check with `dig` from outside against every name server of the
zone. It is a test of a few seconds, and it's worth doing before someone else does.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
