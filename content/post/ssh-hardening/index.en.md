---
title: "SSH hardening: keys, ciphers and keeping intruders out"
description: "SSH is the service door of every system, and the first one attackers try. Key authentication, disabling passwords, modern ciphers and how to shrink the exposed surface."
slug: "ssh-hardening"
date: 2026-09-30T09:00:00+02:00
lastmod: 2026-09-30T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Hardening
    - Linux
keywords:
    - SSH hardening
    - key authentication
    - sshd_config
    - fail2ban
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSSH — sshd_config manual"
    description: "The official documentation of every SSH server option."
    website: https://man.openbsd.org/sshd_config
  - title: "Mozilla — OpenSSH Guidelines"
    description: "Recommended configurations for ciphers and algorithms, maintained by Mozilla."
    website: https://infosec.mozilla.org/guidelines/openssh
---

## Why it matters

SSH is how practically every Linux server gets administered. It is also the first service a
botnet tries to break: on any public IP, the logs show thousands of login attempts a day.
A badly configured SSH (weak passwords, root enabled, old ciphers) is one of the most common
ways in, full stop. SSH hardening is the single change with the best ratio between effort
and security gained.

## The model: keys, not passwords

Public key authentication replaces the password with a cryptographic key pair. The private
key stays on the client and never leaves the machine; the server only keeps the public one.

```mermaid
sequenceDiagram
    participant C as Client (private key)
    participant S as Server (public key in authorized_keys)
    C->>S: login request for user X
    S->>C: challenge (a random nonce)
    Note over C: signs the challenge with the private key
    C->>S: signature
    Note over S: verifies with the public key
    S->>C: access granted
```

A password can be guessed or intercepted; an Ed25519 key, in practice, can't. And since the
server never receives a reusable secret, there is nothing to steal on the server side.

```bash
# generate a modern key (Ed25519) on the client
ssh-keygen -t ed25519 -C "matteo@laptop"

# install it on the server (appends the public key to authorized_keys)
ssh-copy-id -i ~/.ssh/id_ed25519.pub utente@server
```

## The server configuration

The heart of hardening is `/etc/ssh/sshd_config`. These are the lines that matter:

```text {hl_lines=[2,3,4]}
# /etc/ssh/sshd_config
PasswordAuthentication no        # no passwords: keys only
PermitRootLogin no               # root can't log in over SSH; use sudo
KbdInteractiveAuthentication no  # also closes the interactive/PAM route to passwords
PubkeyAuthentication yes
AllowUsers matteo                # only this user can get in
MaxAuthTries 3                   # few attempts per connection
LoginGraceTime 20                # short window to authenticate
```

The three highlighted lines are the decisive ones: they remove password authentication
altogether, which is what brute force targets. With `PasswordAuthentication no`, the botnets'
millions of attempts fail before they even start, because the server doesn't accept that method.

After every change, validate and reload:

```bash
sshd -t                  # checks the syntax: if it fails, do not reload!
systemctl reload sshd
```

> Warning, no way back: before setting `PasswordAuthentication no`, make sure you can log in
> with the key in a **second** session while the first is still open. A mistake here can lock
> you out of the server.

## Modern ciphers and algorithms

SSH negotiates key exchange, encryption and MAC algorithms. Old versions allowed options that
are weak today. Restrict them to the modern ones:

```text
KexAlgorithms curve25519-sha256,curve25519-sha256@libssh.org
Ciphers chacha20-poly1305@openssh.com,aes256-gcm@openssh.com
MACs hmac-sha2-512-etm@openssh.com,hmac-sha2-256-etm@openssh.com
```

MACs in *Encrypt-then-MAC* mode (`-etm`) are preferable. These lists remove CBC, SHA-1 MACs
and Diffie-Hellman exchange over weak groups from the negotiation.

## Shrinking the surface

Besides configuration, two measures reduce exposure:

- **Rate limiting / banning**: `fail2ban` or an nftables rule that limits new connections to
  port 22. It doesn't replace keys, but it cuts the noise in the logs.
- **No SSH on the internet when you can avoid it**: put it behind a VPN (see
  [IPsec vs WireGuard]({{< relref "post/ipsec-vs-wireguard" >}})) or restrict access to known IPs.

```nftables
# limit new SSH attempts to 10 per minute per IP
table inet filter {
    chain input {
        tcp dport 22 ct state new meter ssh { ip saddr limit rate 10/minute } accept
        tcp dport 22 ct state new drop
    }
}
```

Moving SSH to a port other than 22 ("security through obscurity") only reduces log noise, not
the actual risk: it isn't hardening, it's cosmetics.

## Lab

On a VM or a container:

1. Generate an Ed25519 key and install it on the server.
2. Check that key access works, then set `PasswordAuthentication no` and reload.
3. From another terminal, try to force a password (`ssh -o PubkeyAuthentication=no ...`):
   it must be refused.
4. Add the nftables rule and watch the dropped attempts.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I use keys, why should I still disable passwords instead of keeping them as a fallback?</summary>
<p>Because as long as passwords are accepted, the brute force attack surface stays open,
whether or not you use keys. An attacker doesn't know (or care) that you prefer keys: they will
try passwords anyway, and if any account on the system has a weak one, they're in. Keys as an
extra method protect nothing: they only protect when they are the
<em>only</em> method. The password "fallback" is exactly the hole that hardening closes.</p>
</details>
{{< /rawhtml >}}

## Conclusion

SSH hardening comes down to a few principles: keys only, no direct root, modern ciphers,
a small surface. The single line `PasswordAuthentication no` removes on its own the most common
category of attack against exposed servers. Five minutes of work that shuts one of the most
hammered doors on the internet.
