---
title: "File permissions"
description: "rwx for user, group and others: it is the heart of Linux access control, and understanding it properly (octal notation, chmod, chown, umask) avoids the mistakes that open data to people who should not have it. Why one permission too many on a config file or private key is worth a compromise."
slug: "permessi-dei-file"
date: 2026-01-27T09:00:00+01:00
lastmod: 2026-01-27T09:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - Permissions
keywords:
    - permessi file linux
    - chmod ottale
    - umask
    - chown
image: "cover-en.jpg"
toc: true
links:
  - title: "man 1 chmod"
    description: "Changing permissions, symbolic and octal notation."
    website: https://man7.org/linux/man-pages/man1/chmod.1.html
  - title: "man 2 umask"
    description: "The mask that determines the default permissions of new files."
    website: https://man7.org/linux/man-pages/man2/umask.2.html
---

## Why it matters

The [Linux DAC]({{< relref "post/modello-sicurezza-linux" >}}) rests on file permissions. A
permission that is too wide is a silent data leak: a private SSH key readable by the group, a
config file with a database password open to everyone, a script modifiable by people
who should not. No alert goes off, until someone takes advantage. Mastering permissions is
the most basic and most botched skill in administration.

## Reading `ls -l`

```text
-rw-r-----  1  matteo  devs   1240  gen 10 12:00  config.yml
│└┬┘└┬┘└┬┘   │    │      │
│ │  │  └ others: ---    │      │
│ │  └── group: r--      │      └ owning group
│ └───── user: rw-       └ owning user
└ type: - file, d dir, l link
```

Three triplets: **user** (owner), **group**, **others**. Each triplet is `r` (read), `w`
(write), `x` (execute). The kernel picks *only one* triplet: if you are the owner it uses the first; if not
but you are in the group, the second; otherwise the third. They do not add up.

## Octal, quickly

Each triplet is a number: `r=4`, `w=2`, `x=1`, added together.

```text {hl_lines=[2,5]}
rwx = 7   r-x = 5   r-- = 4
rw- = 6   -wx = 3   -w- = 2

644 = rw-r--r--   (file readable by everyone, writable by the owner)
600 = rw-------   (owner only: right for keys and secrets)
755 = rwxr-xr-x   (executable/dir accessible to everyone)
750 = rwxr-x---   (owner full, group executes, others nothing)
```

## chmod and chown in practice

```bash
chmod 600 ~/.ssh/id_ed25519          # private key: only you (SSH insists)
chmod 644 /etc/motd                  # readable by everyone, writable only by root
chmod -R u=rwX,g=rX,o= /srv/app      # X = execute only if dir or already executable
chown -R appuser:appgrp /srv/app     # owner user:group
```

The capital `X` is a handy trick: it applies `x` to directories (which need to be traversed) but not to data
files, so you avoid accidentally making a text file executable.

## umask: the default permissions

When you create a file, its permissions are `666 & ~umask` (for files) and `777 & ~umask` (for dirs).
The umask *subtracts* permissions.

```bash
umask                 # typical: 0022  → new files are born 644, dirs 755
umask 027             # stricter: files 640, dirs 750 ("others" cannot read)
```

Setting `umask 027` for system accounts and services means new files are not readable
by the world by default: a passive defence that does not require remembering `chmod` every time.

## The files that MUST be tight

```bash
# quick audit of permissions on sensitive files
stat -c '%a %U:%G %n' /etc/shadow /etc/gshadow        # expected: 640 or 000, root
stat -c '%a %U:%G %n' ~/.ssh/id_* 2>/dev/null         # expected: 600
find / -xdev -type f -perm -0002 2>/dev/null          # files writable by EVERYONE (world-writable): investigate
find /etc -type f -perm -0004 -name '*.key' 2>/dev/null  # keys readable by others: bad
```

**World-writable** files (`-perm -0002`) are the classic suspect: a file anyone can modify is
a file you cannot trust, especially if it is a script run by root.

## Conclusion

rwx permissions, read properly and kept tight where needed (600 for secrets, umask 027 as default), close
the most trivial and most common data leak. Three bits remain that change the rules of the game and are
a source of serious vulnerabilities when misused: SUID, SGID and the sticky bit. They are the next
chapter, [special permissions]({{< relref "post/permessi-speciali-suid-sgid" >}}).
