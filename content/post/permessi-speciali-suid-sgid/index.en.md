---
title: "Special permissions: SUID, SGID, sticky"
description: "Three bits that change the rules: SUID runs a program with the owner's privileges (often root), SGID with the group's, the sticky bit protects shared directories. SUID is powerful and dangerous: a vulnerable SUID-root binary is a ready-made escalation to root. How to find them, understand them and cut them down."
slug: "permessi-speciali-suid-sgid"
date: 2026-02-03T09:00:00+01:00
lastmod: 2026-02-03T09:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - SUID
keywords:
    - SUID
    - SGID
    - sticky bit
    - privilege escalation
image: "cover-en.jpg"
toc: true
links:
  - title: "GTFOBins"
    description: "Catalogue of Unix binaries that can be abused for escalation, useful for understanding SUID risk."
    website: https://gtfobins.github.io/
  - title: "man 2 setuid"
    description: "How a process changes its own effective UID."
    website: https://man7.org/linux/man-pages/man2/setuid.2.html
---

## Why it matters

[Normal permissions]({{< relref "post/permessi-dei-file" >}}) decide *who can access* a file. Special
permissions change *with which privileges* a program runs, and this is where escalations to
root come from. A **SUID-root** binary runs with root's powers *no matter who* launches it: if that
binary has a flaw, anyone can exploit it to become root. That is why the SUID inventory
is one of a pentester's first checks, and it should be one of yours.

## The three bits

```text {hl_lines=[2,3]}
SUID (4000): the process runs with the UID of the file's OWNER, not of whoever launches it
SGID (2000): runs with the GID of the file's group (on files); inherits the group (on dirs)
Sticky (1000): in a shared dir, only a file's owner can delete it (e.g. /tmp)
```

In `ls` output they show up in place of the `x`:

```bash
ls -l /usr/bin/passwd
# -rwsr-xr-x 1 root root ...   the 's' in place of the owner's x = SUID
#    ^
ls -ld /tmp
# drwxrwxrwt ... the final 't' = sticky bit
```

`passwd` **must** be SUID-root: a normal user runs it, but it has to write to `/etc/shadow`
(owned by root). SUID is the mechanism that lets it do so in a controlled way. The problem is when it is
applied to binaries that do not need it.

## Finding them all

```bash
# full inventory of SUID and SGID files on the system
find / -xdev \( -perm -4000 -o -perm -2000 \) -type f -exec ls -l {} \; 2>/dev/null
```

Compare the list with what you expect. Legitimate SUID-root binaries are few and well known: `passwd`, `su`,
`sudo`, `mount`, `ping` (on older distros), `pkexec`. **Everything else should be
questioned.**

## Why one SUID too many is an escalation to root

The concrete risk: many common programs, if SUID-root, let you execute arbitrary commands with
root privileges. The **GTFOBins** catalogue documents exactly this. Classic example: if `find`
were SUID-root (it is not by default, but it happens by mistake)…

```bash
# IF find is SUID-root, this line gives a root shell to anyone:
find . -exec /bin/sh -p \; -quit
```

It is not a flaw in `find`: it is SUID put where it is not needed. The lesson: **every SUID bit is a delegation of
privileges**, and it should be treated with the same suspicion as an account with root powers.

## Reducing and removing

```bash
# remove SUID from a binary that does not need it
chmod u-s /percorso/al/binario

# mount data partitions with nosuid: SUID bits there are IGNORED by the kernel
#  /etc/fstab:
#  /dev/sdb1  /data  ext4  defaults,nosuid,nodev,noexec  0 2
```

The **`nosuid`** mount option is a strong defence: on partitions that only hold data (`/home`,
`/tmp`, `/data`), it tells the kernel to ignore any SUID bit. So even if an attacker manages to
drop a SUID-root binary there, it is of no use to them. Together with `nodev` and `noexec` it is a classic
filesystem hardening trio.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> the system's SUID binaries were put there by the distribution and have been tested for years. Why worry: isn't it paranoia to inventory them and mount half the system with nosuid?</summary>
<p>The distribution's SUID binaries are the <em>good case</em>, and it is true they are few, known and reviewed; the
risk does not come from them but from everything added around them, and the inventory exists precisely to
separate the two. First, third-party software: external packages, manual installers, custom builds and
old programs add their own SUID bits, sometimes without you noticing, and those do not have the
years of review of core binaries. A single badly written SUID-root binary is a ready-made escalation to root for
anyone who already has unprivileged access, and that is exactly how an attacker turns
limited access (a compromised web server, a stolen account) into total control. Second, even
legitimate SUID binaries have had real serious vulnerabilities: think of pkexec, sudo, or other system binaries
that over the years have had root escalation CVEs. "Tested for years" does not mean "immune", it means
"so far". There is not much you can do about a CVE in sudo except update, but you can shrink the rest of the
surface. Third, the inventory is not paranoia, it is a <em>baseline</em>: the list of SUID binaries on your system
should be short and stable, so when a new one appears you notice it. A SUID-root binary appearing out of
nowhere is a classic sign of compromise (an attacker leaving themselves a persistence backdoor).
On nosuid: you do not mount "half the system" that way, you mount the <em>data-only</em> partitions, where a SUID has
no legitimate reason to exist; system binaries live in <code>/usr</code>, which stays normal.
It is an almost free defence that cancels out a whole attack technique (dropping a SUID binary in /tmp or /home).
The cost is an inventory command now and then and three words in fstab; the benefit is closing the most
direct escalation path there is.</p>
</details>
{{< /rawhtml >}}

## Conclusion

SUID and SGID change execution privileges: very powerful where needed (a few binaries), dangerous
everywhere else. Inventory them, remove the useless ones, and mount data partitions with `nosuid,nodev,noexec`.
SUID is an *implicit* way of granting privileges; there is also an *explicit*, controlled way to do it:
giving a person the power to run commands as root with tracking. That is
[sudo]({{< relref "post/sudo-ed-escalation" >}}), next chapter.
