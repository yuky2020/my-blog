---
title: "SSH hardening"
description: "SSH is the front door of every server and the constant target of automated bruteforce. Moving to key authentication, disabling root login and passwords, restricting who can get in and tightening the algorithms turns the most attacked door into the most solid one. The complete sshd_config, explained line by line."
slug: "hardening-ssh"
date: 2026-02-17T09:00:00+01:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - SSH
keywords:
    - ssh hardening
    - sshd_config
    - autenticazione a chiave
    - disable root login
image: "cover-en.jpg"
toc: true
links:
  - title: "man 5 sshd_config"
    description: "All the SSH server configuration directives."
    website: https://man7.org/linux/man-pages/man5/sshd_config.5.html
  - title: "Mozilla — OpenSSH Guidelines"
    description: "Recommended configurations for SSH algorithms and ciphers."
    website: https://infosec.mozilla.org/guidelines/openssh
---

## Why it matters

Put a server on the Internet and within minutes you'll see SSH login attempts in the logs from addresses
all over the world: bots trying `root`/`admin` with common passwords, non-stop. SSH is the front door and
the constant target. The good news: hardening it is one of the best effort-to-benefit jobs there is. The
guiding idea is to remove what the bots attack, the passwords, and to narrow down who can get in and how.

## The decisive step: keys only

An Ed25519 key can't be guessed by bruteforce the way a password can. Generate the pair on your client,
install the public key on the server, check that you can get in, and *then* disable passwords.

```bash
# on the CLIENT
ssh-keygen -t ed25519 -C "matteo@laptop"
ssh-copy-id -i ~/.ssh/id_ed25519.pub matteo@server
ssh matteo@server    # check that the key works BEFORE removing passwords
```

## sshd_config, line by line

Put the directives in a dedicated drop-in (`/etc/ssh/sshd_config.d/10-hardening.conf`) so updates and
packages don't overwrite them:

```text {hl_lines=[3,5,7,11]}
# /etc/ssh/sshd_config.d/10-hardening.conf
# root never logs in directly: use sudo
PermitRootLogin no
# no passwords: keys only
PasswordAuthentication no
# also closes the "interactive" route to passwords
KbdInteractiveAuthentication no
PubkeyAuthentication yes
AuthenticationMethods publickey
# ONLY these users can SSH in (whitelist)
AllowUsers matteo deploy
# few attempts per connection
MaxAuthTries 3
# 20s to authenticate, then close
LoginGraceTime 20
# turn off what you don't use
X11Forwarding no
AllowAgentForwarding no
```

The number in the file name is not decorative: for each directive sshd keeps the **first** value it meets,
reading the files in alphabetical order. Many cloud machines already have a `50-cloud-init.conf` that turns
passwords back on: with `10-`, yours wins.

`PermitRootLogin no` and `PasswordAuthentication no` alone wipe out almost all bruteforce attempts.
`AllowUsers` is powerful: even if a service account had a weak password, it isn't on the list, so SSH
rejects it outright.

## Modern algorithms

Limit ciphers and key exchange to the strong ones (avoid legacy algorithms):

```text
# same drop-in file
KexAlgorithms sntrup761x25519-sha512@openssh.com,curve25519-sha256,curve25519-sha256@libssh.org
Ciphers chacha20-poly1305@openssh.com,aes256-gcm@openssh.com
MACs hmac-sha2-512-etm@openssh.com,hmac-sha2-256-etm@openssh.com
```

The first key exchange is **post-quantum hybrid**: it also protects you from someone recording traffic
today to decrypt it years from now. If your version is OpenSSH 9.9 or later, put `mlkem768x25519-sha256`
in front. An unknown name stops sshd from starting, so check first with `ssh -Q kex`. With a recent
version the best choice is often to write nothing: the defaults are already good.

## Applying it safely

**Don't lock yourself out.** Validate the configuration and keep one session open while you open a new one
to test.

```bash
sshd -t                      # validates the syntax: if it prints errors, do NOT restart
sshd -T | grep -iE 'permitroot|passwordauth|allowusers'   # the values ACTUALLY in use
systemctl reload sshd        # applies without closing connections (on Debian/Ubuntu: ssh)
# then, from ANOTHER terminal: ssh matteo@server  → if it works, you're fine
```

## Supporting defences

```text {hl_lines=[1,3]}
- fail2ban / sshguard: ban IPs after N failed attempts (less noise in the logs)
- moving off port 22: this is NOT security, it only cuts scanner noise
- restrict SSH at the firewall: accept port 22 only from trusted networks (see the nftables chapter)
- 2FA with PAM: add a second factor (TOTP) on top of the key (see the PAM chapter)
```

Honest note: changing port and running fail2ban **reduce the noise**, they don't replace keys. Real
security is "no passwords + user whitelist + strong keys".

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I already use fail2ban to ban bruteforcers and I change the SSH port, the bots won't find me and won't keep trying. Do I really need to disable passwords and move to keys?</summary>
<p>Yes, because fail2ban and a non-standard port fix the <em>symptom</em> (the noise from mass bots) but
not the <em>vulnerability</em> (a guessable password stays guessable). They are useful as supporting
defences, not as substitutes, and the difference shows as soon as the attacker is not a dumb bot. A port
other than 22 only stops lazy scanners: someone targeting you runs a port scan and finds the SSH service
in seconds, whatever port you use. It's security by obscurity: it lowers the background noise but not the
targeted attacker. fail2ban bans after N attempts, but it doesn't protect against a slow, distributed
attack (few attempts from many IPs, below the threshold), nor against a password that appears in a leak and
is tried just once, successfully, without ever triggering a ban. Above all, both assume there is still
something to guess: as long as passwords are enabled, your server's security depends on the weakest
password among all enabled accounts, possibly including a service or test account you forgot about. Moving
to keys removes the problem at the root: an Ed25519 key can't be bruteforced in human timescales, so
password login attempts simply cannot succeed, banned or not. At that point fail2ban and the port become
what they should be, noise reduction on top of an already solid base, instead of the only thing standing
between you and a compromise. The right order is: first remove what can be guessed (passwords), then add
the supporting measures. Not the other way round.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Keys instead of passwords, no direct root, a user whitelist, modern algorithms and a validated reload: SSH
goes from the most attacked door to the most solid one. SSH is a consumer of the underlying authentication
system; for the second factor, password policies and lockout after too many attempts, you have to go down
to the layer that governs *how* Linux authenticates: [PAM]({{< relref
"post/autenticazione-pam" >}}), the next chapter.
