---
title: "Authentication and PAM"
description: "Under login, SSH and sudo sits PAM, the modular system that decides how Linux authenticates and which rules apply: password quality, lockout after too many attempts, session limits, second factor. Understanding PAM stacks gives you central control over every authentication on the system, without touching individual programs."
slug: "autenticazione-pam"
date: 2026-02-24T09:00:00+01:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - PAM
keywords:
    - PAM
    - pam_faillock
    - pam_pwquality
    - autenticazione linux
image: "cover-en.jpg"
toc: true
links:
  - title: "The Linux-PAM System Administrators' Guide"
    description: "Official guide to configuring PAM stacks."
    website: https://www.man7.org/linux/man-pages/man8/pam.8.html
  - title: "man 8 pam_faillock"
    description: "Locking accounts after repeated authentication failures."
    website: https://man7.org/linux/man-pages/man8/pam_faillock.8.html
---

## Why it matters

`login`, `sshd`, `sudo`, `su`, the screen lock: they all have to authenticate a user, but none of them
implements authentication. They delegate it to **PAM (Pluggable Authentication Modules)**. This means
you can change *how* the system authenticates (require strong passwords, lock out after too many
attempts, add a second factor) by changing PAM once, and the rule applies to all programs together.
It is the central control point for authentication.

## How a PAM stack is built

The files are in `/etc/pam.d/`, one per service (`sshd`, `login`, `sudo`, `common-*` on Debian,
`system-auth` on RHEL). Each line is: **type  control  module  arguments**.

```text {hl_lines=[2,3,4,5]}
# the four TYPES (management groups):
auth      → verifies identity (password, key, token)
account   → is the account valid/enabled/not expired?
password  → rules for CHANGING the password
session   → what to do when a session opens/closes (limits, logs, mounts)
```

The **control** decides how much each module weighs: `required` (must pass, but carries on), `requisite`
(must pass, otherwise stop), `sufficient` (if it passes, that's enough), `optional`. Order matters:
stacks are read top to bottom.

## Strong passwords with pwquality

The `pam_pwquality` module enforces requirements on new passwords (length, character classes, not
based on dictionary words).

```text {hl_lines=[2,4]}
# /etc/security/pwquality.conf
minlen = 14
# at least 3 of: lowercase, uppercase, digits, symbols
minclass = 3
# reject passwords based on common words
dictcheck = 1
retry = 3
```

The modern logic: **length > complexity**. A long passphrase beats a short, convoluted password, and
is easier to remember (so it doesn't end up on a sticky note).

## Blocking local brute force with faillock

`pam_faillock` locks an account after N failed attempts, a defence against brute force on `login`,
`su`, the console.

```text {hl_lines=[3,5]}
# /etc/security/faillock.conf
# lock after 5 failures
deny = 5
# for 15 minutes
unlock_time = 900
# counted within 15 min
fail_interval = 900
```

The file alone is not enough: the module must be **active** in the stack. On RHEL and Fedora you turn it on with `authselect
enable-feature with-faillock`, on Debian you add it to the `common-auth` and `common-account` files.

```bash
faillock --user matteo              # how many failures it has accumulated
faillock --user matteo --reset      # unlock manually
```

## Session limits

`pam_limits` (via `/etc/security/limits.conf`) sets resource caps per user, a defence against
resource exhaustion and fork bombs.

```text {hl_lines=[2,3]}
# /etc/security/limits.conf   (domain  type  item  value)
*           hard    nproc     2048      # max processes per user
*           hard    nofile    8192      # max open files
@developers soft    core      0         # no core dumps for the developers group
```

## Second factor (in brief)

PAM is also where 2FA plugs in: `pam_google_authenticator` adds a TOTP code to the `auth` stack of
`sshd`, so getting in requires *key + code*. It is the way to combine [key-based
SSH]({{< relref "post/hardening-ssh" >}}) with a second factor.

In `sshd_config` you also need `KbdInteractiveAuthentication yes` and `AuthenticationMethods
publickey,keyboard-interactive`: with the values from the SSH chapter, which accept only the key, the code
would never be asked for.

## The golden rule: don't lock yourself out

A mistake in the `auth` stack can prevent *any* login, root included. Always test in a new session
while keeping one open, and know where the backups of the PAM files are.

```text {hl_lines=[2]}
# safety net:
keep a root session open while you edit, and a backup: cp -a /etc/pam.d /etc/pam.d.bak
```

## Conclusion

PAM is the single point from which you govern password quality, lockout after failures, session limits and
second factor: change it there, it applies to everyone. With access closed down (accounts, permissions, sudo,
SSH, PAM), attention moves to what *runs* on the system: services. And on modern Linux services are
managed by systemd: [services and units]({{< relref "post/systemd-servizi-e-unit" >}}), next chapter.
