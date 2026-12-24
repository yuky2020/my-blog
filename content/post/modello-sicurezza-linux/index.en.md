---
title: "The Linux security model"
description: "Before hardening anything you need to understand how Linux decides who can do what: the kernel/userspace split, identity based on UID/GID, the discretionary access control (DAC) of permissions and the special role of root. Every other protection starts from here, and you see why root is both the key and the problem."
slug: "modello-sicurezza-linux"
date: 2026-01-13T09:00:00+01:00
lastmod: 2026-01-13T09:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - Fundamentals
keywords:
    - modello sicurezza linux
    - UID GID
    - DAC
    - kernel userspace
image: "cover-en.jpg"
toc: true
links:
  - title: "The Linux Programming Interface"
    description: "Reference book on processes, credentials and permissions in Linux."
    website: https://man7.org/tlpi/
  - title: "man 7 credentials"
    description: "The manual page on UIDs, GIDs and process credentials."
    website: https://man7.org/linux/man-pages/man7/credentials.7.html
---

## The starting point

You can't harden what you don't understand. Before touching SSH, firewalls or SELinux it helps to have the
basic mechanism clear: *how does the kernel decide whether a process can open that file, kill that
process, open that port?* The answer lies in three ideas (kernel/userspace separation, numeric identity,
discretionary control) and in one exception that cuts across all of them: **root**.

## Kernel and userspace: two worlds

Code runs in two rings. The **kernel** has direct access to hardware and memory; your applications run in
**userspace**, isolated, and to do anything privileged (read a file, use the network) they have to *ask*
the kernel through a **system call**. It is the kernel, at every syscall, that checks permissions. This
boundary is the first security barrier: a userspace process can't bypass the kernel, it can only ask, and
get a yes or an `EACCES`.

```bash
# Watch the syscalls a process runs (and where it is denied access)
strace -f -e trace=openat ls /root 2>&1 | grep -i denied
# openat(AT_FDCWD, "/root", ...) = -1 EACCES (Permission denied)
```

## Identity is a number

To Linux you are not "matteo": you are a **UID** (user ID) and one or more **GIDs** (group IDs). The name
is just a readable label in `/etc/passwd`. Every process carries the credentials of whoever started it, and
the kernel uses *those numbers* to decide.

```bash
id            # uid=1000(matteo) gid=1000(matteo) groups=1000(matteo),27(sudo),...
ps -eo pid,user,comm | head   # every process has an owner
```

A detail that will matter for hardening: there are low UIDs (below 1000, by convention) reserved for
service **system accounts**, and UID **0**, which is special.

## DAC: discretionary control

The default model in Linux is **DAC (Discretionary Access Control)**: every resource has an owner, and
*the owner decides* (at their discretion) the permissions. A file has a user, a group and three permission
triplets; the kernel compares the process UID/GID with those of the file.

```bash
ls -l /etc/shadow
# -rw-r----- 1 root shadow 1234 ... /etc/shadow
#   ^owner root, group shadow: only they read the password hashes
```

"Discretionary" is also its limit: if you are the owner you can open a file to everyone, and no system
policy stops you. That is why **mandatory controls (MAC)** exist (SELinux, AppArmor), which we will see
later: they add a policy the owner *cannot* bypass.

## Root: the key and the problem

UID **0** (root) is the exception: for most DAC checks the kernel simply *doesn't apply them* to root. Root
can read every file, terminate every process, open every port. That makes it both indispensable and target
number one: **compromising root = compromising the system**. The whole series, in a sense, revolves around
one question: *how to give out root's power as little as possible, to as few processes, for as little
time?*

```text {hl_lines=[2,3]}
Practical consequences of this model (we will use them in the next chapters):
  - the fewer processes run as root, the less a compromise of one is worth  → ch. 9, 16
  - permissions must be tight because DAC trusts the owner                  → ch. 3, 4
  - root must be made unreachable directly (sudo, no root over SSH)         → ch. 5, 6
  - you need a policy that not even root/owner can get around (MAC)         → ch. 17, 18
```

## Conclusion

Linux decides access by comparing the numeric credentials of a process with the permissions of resources,
at the kernel boundary, under a discretionary model in which root is the total exception. Keeping this in
mind explains *why* every hardening technique exists. The first place to apply it is the actors of the
system themselves: [users, groups and
accounts]({{< relref "post/utenti-gruppi-account" >}}), next chapter.
