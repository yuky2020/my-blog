---
title: "Namespaces and isolation"
description: "Namespaces give a process a private view of the system (its own PIDs, network, mounts, users), and they are the kernel mechanism containers rest on. Understanding them explains how to isolate a service and why containers aren't magic. unshare, the namespace types, user namespaces to run a 'fake' root, and systemd-nspawn as a lightweight container."
slug: "namespaces-e-isolamento"
date: 2026-06-09T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - Namespaces
keywords:
    - namespaces linux
    - unshare
    - user namespace
    - isolamento container
image: "cover-en.jpg"
toc: true
links:
  - title: "man 7 namespaces"
    description: "The kernel's namespace types and how they work."
    website: https://man7.org/linux/man-pages/man7/namespaces.7.html
  - title: "man 1 unshare"
    description: "Running a process in new namespaces."
    website: https://man7.org/linux/man-pages/man1/unshare.1.html
---

## Why it matters

So far we have confined processes with permissions, capabilities and MAC, but they all shared the same view
of the system. **Namespaces** go a step further: they give a process a *private* view of a
resource, as if it had a system all to itself. A process in a PID namespace sees only its own
processes; in a network namespace, its own network stack. It is the mechanism **containers** are built
with, and understanding it demystifies what they really are (not virtual machines, but processes isolated by the
kernel) and how to use them to isolate a service.

## The namespace types

```text {hl_lines=[2,6,8]}
PID     → private process tree (inside, your process is PID 1; it can't see the others)
NET     → its own interfaces, routing, firewall
MNT     → private mount table (its own view of the filesystem)
UTS     → its own hostname
IPC     → separate shared memory / message queues
USER    → its own UID/GID mapping (root "inside" ≠ root "outside") ← key for security
CGROUP  → its own view of cgroups
TIME    → its own boot/monotonic clocks
```

## Seeing and creating them by hand

```bash
lsns                               # list the active namespaces and the processes using them
ls -l /proc/$$/ns/                 # the namespaces of your current shell

# create a process with new PID and mount namespaces (needs privilege or a userns)
unshare --pid --mount --fork --mount-proc bash
ps aux        # inside: you see very few processes: you are "alone" in your PID namespace
```

## The user namespace: a "fake" root

The most interesting one for security is the **user namespace**: it lets an unprivileged user have
root powers *inside* the namespace, while remaining a normal user *outside*. So a process
can do "root" operations in its isolated world without being root on the real system.

```bash
# root inside, normal user outside: no real privilege gained
unshare --user --map-root-user bash
id        # inside: uid=0(root), but it is root only in this namespace
```

There is a flip side: inside that world the user reaches parts of the kernel usually reserved for root, and several
flaws have been found there. That's why some distributions restrict unprivileged user namespaces, as Ubuntu has since 24.04: if the
command fails, that's the reason.

It is the foundation of **rootless containers** (rootless Podman): the container "believes" it has root, but on the
host system it is confined to the privileges of a normal user. A huge reduction in risk compared with
containers running as real root.

## systemd-nspawn: a lightweight container

systemd includes a minimal container manager, handy to isolate a service or to test in a
separate environment without installing Docker/Podman.

```bash
# start a shell in a directory-based container (a "souped-up chroot")
systemd-nspawn -D /var/lib/machines/test
# with network and user isolation:
systemd-nspawn -D /var/lib/machines/test --private-network -U
```

## The link with hardening

Namespaces are the reason [systemd sandboxing]({{< relref
"post/systemd-hardening-servizi" >}}) works: directives such as `PrivateTmp`, `ProtectHome`,
`PrivateNetwork` create dedicated namespaces for the service. They also explain why a container **is not a
perfect security barrier**: it shares the kernel with the host, so a kernel vulnerability
can allow an escape. Containers isolate, but strong confinement still needs reduced
capabilities, seccomp and MAC: the same tools as in the previous chapters, applied inside the container.

## Conclusion

Namespaces give private views of PIDs, network, mounts and users: they are the building block of containers and
systemd sandboxing, and user namespaces allow a "fake" root without real privileges. Isolation
aside, one last layer remains to be hardened, the deepest one, where the parameters of the system
itself live: [kernel hardening with sysctl]({{< relref "post/kernel-hardening-sysctl" >}}), the next
chapter.
