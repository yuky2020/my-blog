---
title: "Linux hardening in practice: the series"
description: "A 24-chapter series on really securing a Linux system, command after command: from the permission model to SSH, sudo, PAM, systemd sandboxing, nftables, SELinux/AppArmor, auditd, LUKS, kernel hardening and CIS. Not abstract theory but real configurations, with examples you can copy and verify."
slug: "linux-hardening-la-serie"
date: 2026-01-06T09:00:00+01:00
lastmod: 2026-01-06T09:00:00+01:00
weight: 2
categories:
    - Security
tags:
    - Linux
    - Hardening
    - Sysadmin
    - Roadmap
keywords:
    - linux hardening
    - sicurezza linux
    - sysadmin
    - roadmap linux
image: "cover-en.jpg"
toc: true
---

## Why this series

A freshly installed Linux server is convenient and insecure: listening services you don't need, a
root account reachable over SSH with a password, broad permissions, no auditing. **Hardening** means
methodically reducing all of this (the attack surface, the privileges, the paths for moving inside
the system) until only what is needed stays active, with the minimum of permissions, under observation.

This series is deliberately **practical**. No lists of "best practices" without context: every
chapter explains *why* a control matters and then shows the **real commands and configurations** to
apply and verify it. The examples are meant for mainstream distributions (Debian/Ubuntu and
RHEL/Fedora); where they differ, I say so.

## How to read it

The order builds from the bottom up: first the model (users, permissions), then access (sudo, SSH, PAM),
then services and the network, maintenance, advanced controls (capabilities, SELinux/AppArmor),
monitoring (auditd, journald, AIDE) and finally isolation, kernel and automation.

## The chapters

**Foundations**
1. [The Linux security model]({{< relref "post/modello-sicurezza-linux" >}})
2. [Users, groups and accounts]({{< relref "post/utenti-gruppi-account" >}})
3. [File permissions]({{< relref "post/permessi-dei-file" >}})
4. [Special permissions: SUID, SGID, sticky]({{< relref "post/permessi-speciali-suid-sgid" >}})

**Access**
5. [sudo and controlled escalation]({{< relref "post/sudo-ed-escalation" >}})
6. [Hardening SSH]({{< relref "post/hardening-ssh" >}})
7. [Authentication and PAM]({{< relref "post/autenticazione-pam" >}})

**Services and processes**
8. [systemd: services and units]({{< relref "post/systemd-servizi-e-unit" >}})
9. [Sandboxing services with systemd]({{< relref "post/systemd-hardening-servizi" >}})
10. [Processes, resources and cgroups]({{< relref "post/processi-e-risorse-cgroups" >}})

**Network**
11. [Firewall with nftables]({{< relref "post/firewall-nftables" >}})
12. [Reducing the network surface]({{< relref "post/superficie-di-rete-servizi" >}})

**Maintenance and boot**
13. [Updates and package management]({{< relref "post/aggiornamenti-e-pacchetti" >}})
14. [Secure boot and GRUB]({{< relref "post/boot-e-secure-boot" >}})
15. [Disk encryption with LUKS]({{< relref "post/cifratura-dischi-luks" >}})

**Advanced controls**
16. [Capabilities: beyond all-or-nothing root]({{< relref "post/capabilities-linux" >}})
17. [SELinux]({{< relref "post/selinux" >}})
18. [AppArmor]({{< relref "post/apparmor" >}})

**Monitoring**
19. [Auditing with auditd]({{< relref "post/auditd" >}})
20. [Logging and journald]({{< relref "post/logging-journald" >}})
21. [File integrity with AIDE]({{< relref "post/integrita-file-aide" >}})

**Isolation, kernel, automation**
22. [Namespaces and isolation]({{< relref "post/namespaces-e-isolamento" >}})
23. [Kernel hardening with sysctl]({{< relref "post/kernel-hardening-sysctl" >}})
24. [CIS Benchmark and automation]({{< relref "post/cis-benchmark-e-automazione" >}})

## The common thread

Three principles run through every chapter: **least privilege** (give as little as possible, to people and
processes), **minimal surface** (what doesn't exist can't be attacked), and **visibility** (a system you
don't observe is a system you know nothing about). We start from the model that makes everything else
understandable: [how Linux decides who can do what]({{< relref "post/modello-sicurezza-linux" >}}).
