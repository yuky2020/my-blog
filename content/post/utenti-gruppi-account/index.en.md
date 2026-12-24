---
title: "Users, groups and accounts"
description: "Every account is a potential way in: service accounts with no login, weak passwords, forgotten accounts that stay active. How to read passwd and shadow, tell system accounts from human ones, lock what shouldn't log in and keep the list of who can get in tidy."
slug: "utenti-gruppi-account"
date: 2026-01-20T09:00:00+01:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - Account
keywords:
    - etc passwd
    - etc shadow
    - account di sistema
    - nologin
image: "cover-en.jpg"
toc: true
links:
  - title: "man 5 passwd"
    description: "Format of the system accounts file."
    website: https://man7.org/linux/man-pages/man5/passwd.5.html
  - title: "man 5 shadow"
    description: "Format of the file holding password hashes and expiry policies."
    website: https://man7.org/linux/man-pages/man5/shadow.5.html
---

## The problem

Every account that can authenticate is a door. Many of these doors are useless: service accounts
created by packages, test users nobody removed, accounts of former colleagues. An attacker who
brute-forces or reuses leaked credentials is looking for exactly these forgotten doors. The first job
in account hardening is *knowing who's there* and *closing what shouldn't get in*.

## Reading passwd and shadow

Accounts live in two files. `/etc/passwd` (readable by everyone) lists the accounts; `/etc/shadow`
(root only) holds the password hashes and the expiry policies.

```bash
# passwd format: name:x:UID:GID:comment:home:shell
grep -E ':[0-9]{4,}:' /etc/passwd    # accounts with UID >= 1000 = typically humans
getent passwd | awk -F: '$3>=1000 && $3<65534 {print $1, $3, $7}'
```

The key field for security is the last one: the **shell**. A service account should not have an
interactive shell.

```bash
# system accounts (UID < 1000) that still have a login shell = suspicious
awk -F: '$3<1000 && $7 ~ /sh$/ {print $1, $3, $7}' /etc/passwd
```

## Service accounts: no login

Daemons (nginx, postgres, ...) run under dedicated accounts that **must not be able to log in**. The
right shell for them is `/usr/sbin/nologin` (or `/bin/false`): if someone tries to authenticate,
they get rejected.

```bash
# set nologin on a service account
usermod -s /usr/sbin/nologin postgres

# lock an account's password (password login impossible; the ! in shadow)
passwd -l nomeutente
passwd -S nomeutente          # status: L = locked, P = password set, NP = no password
```

Two things to know before using them. On Debian the `postgres` account is created with a shell, because administrators need it:
with `nologin`, `su - postgres` stops working, while `sudo -u postgres psql` keeps working. And `passwd -l`
locks **only the password**: whoever has an SSH key still gets in. To really close an account, expire it with
`chage -E 0 nomeutente`.

Watch out for `NP` (no password): a passwordless account that accepts logins is a serious hole.

```bash
# find accounts with an EMPTY password (very serious)
awk -F: '($2==""){print $1" NON ha password!"}' /etc/shadow
```

## Expiry and policy

`chage` manages the life of a password: expiry, minimum/maximum interval, warning. Don't overdo it
(passwords that expire too often push people towards weak ones), but on sensitive accounts you need it.

```bash
chage -l matteo                 # show the expiry dates
chage -M 365 -W 14 matteo       # max 365 days, warn 14 days before
```

## Keeping the list clean

```text {hl_lines=[2,4]}
Periodic account checks:
  - who has UID 0 besides root? (there should be NOBODY else)
  - who belongs to the powerful groups: sudo/wheel, docker, adm?
  - are there accounts of people who are gone?
  - are there accounts with no password, or with a shell where it isn't needed?
```

```bash
# who else has UID 0 (= root powers)? should print only "root"
awk -F: '$3==0 {print $1}' /etc/passwd

# members of the group that grants sudo (sudo on Debian, wheel on RHEL)
getent group sudo wheel docker
```

The **docker** group deserves a note: whoever belongs to it can, in practice, become root (by mounting
the host filesystem into a container). Treat it like membership in wheel/sudo.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> the package manager creates service accounts already configured with nologin. Why check them by hand if the distribution does the right thing by default?</summary>
<p>Because "by default" covers the clean case but not the reality of a system that has been lived in, and
problems nest precisely in the deviations from the default. First, not every package is careful:
third-party software, downloaded install scripts, old packages or inherited configurations may create
accounts with login shells "because it was handy during development". Second, systems change hands: an
account created as nologin can be modified over time (someone gives it a shell to debug and never takes
it back, a restore from backup brings back an old configuration, a migration copies accounts without
reviewing them). Third, the check isn't only there to catch the packager's mistake, but to keep a
<em>baseline</em>: knowing exactly which accounts exist and which can authenticate is what lets you
notice when a new, unexpected one shows up, which is one of the classic signs of a compromise (an
attacker creating a persistence account). You're not distrusting the distribution: you're building
knowledge of "what is normal" on <em>your</em> system, without which you can't recognise the anomaly.
The command that lists UID 0 users or passwordless accounts costs seconds, and it belongs in your
periodic checks precisely because the only time you discover one account too many mustn't be after it
has been used against you.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Knowing which accounts exist, giving services `nologin`, locking useless passwords, watching who has
UID 0 and who belongs to powerful groups: that's basic access hygiene. But deciding *who can get in*
is half the job; the other half is what each one can *touch* once inside: [file
permissions]({{< relref "post/permessi-dei-file" >}}), next chapter.
