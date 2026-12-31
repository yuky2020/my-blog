---
title: "Terrapin: truncating the SSH handshake, and the strict kex countermeasure"
description: "A man-in-the-middle can't decrypt SSH, but it can delete one packet at the very start of the connection without anyone noticing. Terrapin (CVE-2023-48795) abuses the Binary Packet Protocol sequence numbers to truncate extension negotiation and downgrade security. How it works, why it only hits ChaCha20-Poly1305 and CBC-EtM, and how strict key exchange closes it."
slug: "terrapin-attack-ssh-strict-kex"
date: 2026-12-31T09:00:00+02:00
lastmod: 2026-12-31T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Hardening
    - Linux
    - Attacks
keywords:
    - Terrapin
    - CVE-2023-48795
    - strict key exchange
    - SSH
    - prefix truncation
    - chacha20-poly1305
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "NVD — CVE-2023-48795"
    description: "The official advisory for Terrapin: prefix truncation against the SSH transport protocol."
    website: https://nvd.nist.gov/vuln/detail/CVE-2023-48795
  - title: "OpenSSH — release notes 9.6"
    description: "The release that introduces strict key exchange: sequence-number reset and rejection of extra messages during KEX."
    website: https://www.openssh.com/txt/release-9.6
  - title: "terrapin-attack.com"
    description: "The researchers' site: USENIX Security 2024 paper, mechanism details, and a vulnerability scanner."
    website: https://terrapin-attack.com/
  - title: "RFC 8308 — Extension Negotiation in SSH"
    description: "The SSH_MSG_EXT_INFO message that Terrapin deletes to downgrade negotiation."
    website: https://www.rfc-editor.org/rfc/rfc8308
---

## Why it matters

The integrity of an SSH channel isn't only about the data after login: it begins at the handshake. Before
encryption kicks in, client and server exchange their algorithm lists and key-exchange messages in the
clear. The assumption is that, once keys are negotiated, nobody could have tampered with that phase without
the MAC catching it.

Terrapin (CVE-2023-48795, December 2023) breaks exactly this assumption. A man-in-the-middle decrypts
nothing and steals no keys: it **deletes a single packet** at the start of the session, in a way that keeps
the MAC of the following packets valid. The packet it wants gone is `SSH_MSG_EXT_INFO`, the extension
negotiation from [RFC 8308](https://www.rfc-editor.org/rfc/rfc8308): removing it downgrades the connection —
weaker signature algorithms, anti-timing countermeasures switched off — without leaving a trace. It's an
attack on *handshake integrity*, not on confidentiality.

## How it works

Every Binary Packet Protocol packet carries an implicit **sequence number**: a 32-bit counter that starts
at zero and goes up by one per packet, during the KEX too. It never travels on the wire, but it feeds the
MAC computation (or the AEAD nonce). That's how the receiver notices a missing packet: the counter would
fall out of step and the next packet's MAC would fail.

```mermaid
sequenceDiagram
    participant C as Client
    participant M as MitM
    participant S as Server
    C->>M: banner + KEXINIT (seq 0,1…)
    M->>S: forward
    M->>C: injected SSH_MSG_IGNORE (client seq +1)
    Note over C: RX counter now offset by +1
    S->>M: NEWKEYS → encryption active
    M->>C: forward NEWKEYS
    S->>M: SSH_MSG_EXT_INFO (first encrypted packet)
    M--xC: drops it (−1)
    Note over C: +1 injection and −1 deletion cancel out:<br/>the next packet's MAC still verifies
```

The trick is to make the two tampering steps cancel. The attacker injects a harmless, unauthenticated
message — `SSH_MSG_IGNORE`, legal in the clear during the handshake — which bumps the victim's receive
counter by one. Then, as soon as encryption is active, it deletes the first encrypted packet. The offset
introduced by the two steps is

$$\Delta_{\text{seq}} = (\text{injected}) - (\text{deleted}) = 1 - 1 = 0,$$

so the sequence number the victim expects lines up again with the sender's, and MAC verification of the
following packets succeeds. A packet has vanished and nobody saw an error.

Why doesn't this work with any cipher? Only two modes let the deletion slip by unnoticed:
`chacha20-poly1305@openssh.com` and **CBC ciphers in Encrypt-then-MAC** (`*-cbc` with a `*-etm@openssh.com`
MAC). With AES-GCM or CTR ciphers the construction binds length and content so that the cut still produces
an error. Terrapin lives in that narrow window — but `chacha20-poly1305` is often the first cipher
negotiated, so the window is anything but theoretical.

## The attack

The target is `SSH_MSG_EXT_INFO`, which is (optionally) the **first** message sent right after `NEWKEYS`:
that's where extensions like `server-sig-algs` or OpenSSH's anti-timing countermeasure live. Deleting it
doesn't decrypt the session, but it makes the victim believe the peer doesn't support those extensions: a
silent downgrade.

The precondition is that the session negotiates a vulnerable cipher. You read it in the clear from the
KEXINIT, and a plain `ssh -vv` is enough to see it. Here a server that offers `chacha20-poly1305` as its
first choice:

```console {hl_lines=[2,5]}
$ ssh -vv -p 2222 host 2>&1 | grep -iE "KEX algorithms|cipher:"
debug2: KEX algorithms: sntrup761x25519-sha512@openssh.com,curve25519-sha256,…,ext-info-c,kex-strict-c-v00@openssh.com
debug2: KEX algorithms: curve25519-sha256,ext-info-s,kex-strict-s-v00@openssh.com
debug1: kex: server->client cipher: chacha20-poly1305@openssh.com MAC: <implicit> compression: none
debug1: kex: client->server cipher: chacha20-poly1305@openssh.com MAC: <implicit> compression: none
```

The two `KEX algorithms` lines are the lists client and server exchange **in the clear**: here the defense
markers already show up (`kex-strict-c-v00@openssh.com` on the client, `kex-strict-s-v00@openssh.com` on the
server), more on which shortly. The negotiated cipher is `chacha20-poly1305@openssh.com`: without strict
kex, this is exactly the combination Terrapin can truncate.

The researchers' scanner (`Terrapin_Scanner`) or `ssh-audit` tell you in one shot whether an endpoint is
exposed. Don't take it on faith: the vulnerability lives in the *pair* of peers, not in one alone.

## The defense

The fix isn't a patch to the cipher but a change to the handshake rules, **strict key exchange**, introduced
in OpenSSH 9.6. It does two things:

1. during the KEX, any "extra" or unexpected message (`SSH_MSG_IGNORE`, `SSH_MSG_DEBUG`…) **aborts the
   connection** instead of being ignored: the injection is caught at once;
2. sequence numbers are **reset to zero** after each `NEWKEYS`, so an injection done earlier can no longer
   offset the counter afterwards.

It is negotiated as a pseudo-algorithm inside the first KEXINIT (`kex-strict-{c,s}-v00@openssh.com`). Since
the KEXINIT feeds the exchange hash, the attacker can't remove the marker without making the KEX fail: the
defense can't be stripped. The only condition is that **both** peers support it.

Beyond upgrading client and server to OpenSSH ≥ 9.6, it's worth dropping the CBC ciphers while keeping the
`-etm` MACs (harmless when paired with non-CBC ciphers). In `/etc/ssh/sshd_config`:

```text {hl_lines=[2,3]}
# strict kex is automatic on 9.6+; here we shrink the surface
Ciphers chacha20-poly1305@openssh.com,aes256-gcm@openssh.com,aes256-ctr
MACs hmac-sha2-512-etm@openssh.com,hmac-sha2-256-etm@openssh.com
KexAlgorithms sntrup761x25519-sha512@openssh.com,curve25519-sha256
```

Verification is done with `ssh-audit`, which recognizes the markers and recalls the two-peer condition:

```console {hl_lines=[2,4]}
$ ssh-audit -p 2222 host
(kex) kex-strict-s-v00@openssh.com   -- [info] … counter-measure to the Terrapin attack (CVE-2023-48795)
(enc) chacha20-poly1305@openssh.com  -- [info] available since OpenSSH 6.5
(enc) aes256-cbc                     -- [warn] using weak cipher mode
(rec) -aes256-cbc                    -- enc algorithm to remove
```

The tool's key message: the server correctly supports strict kex, but as long as a *non*-upgraded peer can
still negotiate `chacha20-poly1305` or an `aes256-cbc`, the channel with that peer stays vulnerable. The
defense is real only when it's on both sides — the same principle as
[SSH hardening]({{< relref "post/ssh-hardening" >}}): narrow negotiation down to what's sound, on client and
server alike.

## Lab

You need OpenSSH ≥ 9.6 (check with `ssh -V`). Run a throwaway `sshd` on a high port, without touching the
system one:

```bash {hl_lines=[8,9]}
cd "$(mktemp -d)"
ssh-keygen -q -t ed25519 -f hostkey -N ''
cat > sshd_config <<EOF
Port 2222
ListenAddress 127.0.0.1
HostKey $(pwd)/hostkey
UsePAM no
Ciphers chacha20-poly1305@openssh.com,aes256-cbc
MACs hmac-sha2-256-etm@openssh.com
EOF
/usr/sbin/sshd -f "$(pwd)/sshd_config" -D -E "$(pwd)/sshd.log" &
```

1. Run `ssh -vv -p 2222 127.0.0.1` (valid credentials aren't needed: reaching the KEX is enough). In the
   `KEX algorithms` lines, do you find `kex-strict-c-v00@openssh.com` and `kex-strict-s-v00@openssh.com`?
   Which cipher gets negotiated?
2. Install `ssh-audit` (`pip install ssh-audit`) and run it against `-p 2222 127.0.0.1`. What does it say
   about Terrapin? Why does it still flag a warning even though strict kex is present?
3. Remove `aes256-cbc` from the `Ciphers` line, restart `sshd` and repeat `ssh-audit`. Does the Terrapin
   warning go away or stay? And if an old (pre-9.6) *client* connected, would the combination be at risk
   again?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li>Yes: both markers show up because OpenSSH 9.6+ always advertises them. The negotiated cipher is
<code>chacha20-poly1305@openssh.com</code> — one of the two modes Terrapin can truncate, but protected here
by strict kex because the client supports it too.</li>
<li><code>ssh-audit</code> recognizes <code>kex-strict-s-v00@openssh.com</code> as a counter-measure to
CVE-2023-48795. The warning stays because the protection depends on <em>both</em> peers: as long as the
server offers <code>chacha20-poly1305</code> or <code>aes256-cbc</code>, a non-upgraded peer can still
create a vulnerable channel. Your strict kex doesn't defend the other peer.</li>
<li>The warning about <code>aes256-cbc</code> goes away (only the note on the <code>-etm</code> MACs remains,
and those are harmless with non-CBC ciphers). But with a pre-9.6 client negotiating
<code>chacha20-poly1305</code> without strict kex, the channel <em>with that client</em> becomes truncatable
again: the defense is negotiated per session, it isn't a property of the server alone. To clean up:
<code>pkill -f "sshd_config"</code>.</li>
</ol>
</details>
{{< /rawhtml >}}

## Conclusion

Terrapin is a useful reminder: SSH's cryptography is solid, but a protocol's integrity also depends on its
margins — the cleartext messages before encryption starts, the implicit counters that keep everything
aligned. An attacker who can read nothing can still *remove* something, if the design lets them. The right
fix wasn't to make the cipher stronger, but to make the handshake rigid: no extra messages during the KEX,
counters reset at every rekey. The takeaway is that a negotiated defense is only worth something when it's
on both sides — upgrade client and server, and check with `ssh-audit` that they really are.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
