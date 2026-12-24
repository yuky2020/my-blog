---
title: "SSH Certificates: short-lived authentication with no authorized_keys to manage"
description: "Static SSH keys never expire and are hard to revoke: every authorized_keys is a list you sync by hand on every host. How an SSH CA works, how to sign short-lived certificates and how to get rid of key distribution."
slug: "ssh-certificates-ca"
date: 2026-11-11T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Hardening
    - Linux
    - Zero Trust
keywords:
    - SSH certificates
    - TrustedUserCAKeys
    - ssh-keygen -s
    - certificate authority SSH
    - short-lived credentials
image: "cover-en.jpg"
toc: true
math: false
links:
  - title: "OpenSSH — certificate format (ssh-keygen, CERTIFICATES section)"
    description: "The official specification of the SSH certificate format, signature and critical options/extensions."
    website: https://man.openbsd.org/ssh-keygen#CERTIFICATES
  - title: "OpenSSH — ssh-keygen manual"
    description: "Certificate signing options (-s, -I, -n, -V, -z) in the command that generates SSH keys."
    website: https://man.openbsd.org/ssh-keygen
  - title: "OpenSSH — sshd_config manual"
    description: "The TrustedUserCAKeys, RevokedKeys and AuthorizedPrincipalsFile directives for validating certificates server-side."
    website: https://man.openbsd.org/sshd_config
  - title: "HashiCorp Vault — SSH Secrets Engine"
    description: "A production-ready SSH CA implementation with API signing and central policies."
    website: https://developer.hashicorp.com/vault/docs/secrets/ssh
---

## Why it matters

[SSH hardening]({{< relref "post/ssh-hardening" >}}) gets rid of passwords, but leaves a
problem that public keys don't solve on their own: every authorised key is a line in
`~/.ssh/authorized_keys`, on every host, for every user. When an employee leaves, you have to
find and remove their key from hundreds of servers. When a laptop is compromised, its
key stays valid until someone revokes it everywhere, by hand. There is no expiry: a key
generated in 2019 and never rotated is still perfectly valid today.

An **SSH CA** turns the problem around. Hosts no longer trust a list of individual users' public
keys: they trust a single public key, the CA's. A user no longer authenticates with a bare key,
but with a **certificate** that the CA has signed and that expires on its own after a few minutes
or hours. Removing someone's access no longer means touching any host: you just stop signing
new certificates for them.

## How it works

The model is the same as an X.509 PKI, only simpler: no chain of intermediate CAs, no
OCSP, a single binary format defined by OpenSSH itself.

```mermaid
sequenceDiagram
    participant U as User
    participant CA as SSH CA (step-ca / Vault)
    participant H as Target host

    U->>CA: signing request (public key + identity, e.g. via SSO)
    CA->>CA: verifies identity, applies policy (principals, TTL, commands)
    CA-->>U: signed certificate (valid for a few minutes/hours)
    U->>H: SSH with private key + certificate
    H->>H: checks CA signature (TrustedUserCAKeys) and validity/principals
    H-->>U: access granted, no authorized_keys to update
    Note over H: after expiry the certificate stops working: nothing to revoke
```

An SSH user certificate contains, among other fields, the public key being certified, the
type (`user` or `host`), one or more **principals** (the usernames it is valid for), a validity
window (`valid_after`/`valid_before`) and optionally extensions that restrict what you can do
(no port forwarding, no agent forwarding, a forced command). All of this is signed with the CA's
private key, and that signature is what `sshd` verifies. It doesn't need to know the individual
user's key, it only needs to trust the CA.

## Creating the CA and signing a user certificate

For testing, an SSH CA is just a key pair like any other:

```bash
# CA key (protect it as the most critical secret in the infrastructure:
# use an HSM/Vault/step-ca in production, not a file on a laptop)
ssh-keygen -t ed25519 -f ssh_ca -C "ssh-user-ca" -N ""

# The user generates (or already has) their own key pair, as usual
ssh-keygen -t ed25519 -f id_ed25519_utente -N ""

# The CA signs the user's public key: out comes a short-lived certificate
ssh-keygen -s ssh_ca -I "mrossi-2026-11-11" \
    -n mrossi,deploy \
    -V +8h \
    id_ed25519_utente.pub
```

The result is `id_ed25519_utente-cert.pub`: not a new key, but the original key plus the CA's
signature, the principals (`mrossi`, `deploy`) and the 8-hour validity window. `ssh` picks it up
automatically if it sits next to the private key with that suffix, with no extra client-side
flags.

## The defence: configuring the server to trust the CA

On the `sshd` side, the only change is telling the server to trust the CA's public key
instead of managing `authorized_keys` for every user:

```nginx {hl_lines=[2,5,8]}
# /etc/ssh/sshd_config
TrustedUserCAKeys /etc/ssh/ssh_ca.pub

# Map the certificate principals to the real system usernames
AuthorizedPrincipalsFile /etc/ssh/principals/%u

# Immediate revocation: list of keys/certificates to reject anyway,
# useful if a long-lived certificate is compromised before it expires
RevokedKeys /etc/ssh/revoked_keys.kh

PasswordAuthentication no
PubkeyAuthentication yes
```

With this configuration, `authorized_keys` can stay empty or not exist at all: `sshd` accepts
any key that comes with a valid certificate signed by the CA, with a principal listed in
`AuthorizedPrincipalsFile` and not expired. There are no static keys left to push out,
rotate or delete host by host: access control happens in one place, at signing time.

Two details keep you from locking yourself out: the file in `/etc/ssh/principals/` must exist for **every** user who logs in with a
certificate, and the `RevokedKeys` file must exist and be readable, even if empty, otherwise `sshd` rejects **all**
keys. And expiry applies to new logins: a session that is already open stays open.

`RevokedKeys` remains a safety net for when you need to invalidate something *before* its
natural expiry (the CA key itself, say, or a certificate with an odd TTL issued by mistake).
With TTLs of a few hours, though, day-to-day operation almost entirely stops depending on
revocation lists, which are exactly the operational weak spot of static keys.

## Lab

Goal: set up a small local SSH CA and watch a certificate stop working at expiry, without
touching the server.

1. Generate `ssh_ca` and a user key pair as in the examples above, on a test VM.
2. Point `TrustedUserCAKeys` on the server at the CA's public key and restart
   `sshd`.
3. Sign a certificate with `-V +2m` (two minutes) and connect: access works.
4. Wait for it to expire and retry with the same certificate, without signing a new one.

{{< rawhtml >}}
<details>
<summary><strong>What to look for and why it happens</strong></summary>
<p>After the two minutes, <code>ssh</code> rejects the certificate with an error along the lines of
<em>"Certificate invalid: expired"</em>, even though the user's private key is identical to
before and the server hasn't changed at all. The difference isn't in the key: it's in the
certificate, which carries a validity window signed by the CA and checked locally by
<code>sshd</code> by comparing the certificate's times with the system clock (hence
the importance of NTP being in sync on every host). To get access back you just
ask the CA for a new certificate for the same key: no need to touch
<code>authorized_keys</code> or reconfigure anything on the server. This
decoupling (identity at the CA, verification at the host) is exactly what turns access revocation
into a single operation instead of one per machine.</p>
</details>
{{< /rawhtml >}}

## Conclusion

An SSH CA doesn't add a new layer of cryptographic security over classic public keys:
it uses the same cryptography, but changes where trust lives. From a list of keys
copied to every host, to a single signature verified locally, with an expiry that does the job
that would otherwise need manual revocation. It's the same principle as [Zero Trust]({{< relref "post/zero-trust-i-cinque-principi" >}}):
no long-lived credential that stays valid forever if stolen.

[Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
