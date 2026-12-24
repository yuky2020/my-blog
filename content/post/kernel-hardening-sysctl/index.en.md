---
title: "Kernel hardening with sysctl"
description: "The kernel exposes hundreds of parameters that change network and memory behaviour, and some of them matter for security: anti-spoofing protections, defences against malicious links, restrictions on ptrace and dmesg, ASLR. A commented sysctl file with the hardening settings worth applying, and what each one does. Plus blocking useless kernel modules."
slug: "kernel-hardening-sysctl"
date: 2026-06-16T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - Kernel
keywords:
    - sysctl hardening
    - kernel hardening
    - ASLR
    - module blacklist
image: "cover-en.jpg"
toc: true
links:
  - title: "man 8 sysctl"
    description: "Reading and writing kernel parameters at runtime."
    website: https://man7.org/linux/man-pages/man8/sysctl.8.html
  - title: "Kernel Self Protection Project"
    description: "Guidelines on Linux kernel protections."
    website: https://kernsec.org/wiki/index.php/Kernel_Self_Protection_Project
---

## Why it matters

The kernel is the heart of the system, and many of its behaviours are tuned with **sysctl** parameters.
Some are relevant to security: how it treats suspicious packets, how much it protects process
memory, how much it exposes to unprivileged processes. The defaults are chosen for compatibility, not for
maximum security, and hardening them costs one configuration file. It is not the first thing to do
(access and services come first), but it is a solid finishing touch.

## How to apply them

```bash
sysctl net.ipv4.ip_forward            # read a parameter
sysctl -w kernel.kptr_restrict=2      # set it at runtime (temporary)
# persistent: put the lines in /etc/sysctl.d/*.conf
sysctl --system                       # reload all sysctl.d files
```

## A commented hardening file

```text {hl_lines=[3,12,18,24,29]}
# /etc/sysctl.d/99-hardening.conf

# --- Network: anti-spoofing and suspicious packets ---
# reverse path filter: drop packets with an impossible source
net.ipv4.conf.all.rp_filter = 1
# ignore ICMP redirects (possible MITM)
net.ipv4.conf.all.accept_redirects = 0
net.ipv6.conf.all.accept_redirects = 0
# drop packets with source routing
net.ipv4.conf.all.accept_source_route = 0
# log packets with impossible addresses
net.ipv4.conf.all.log_martians = 1
# defence against SYN floods
net.ipv4.tcp_syncookies = 1

# --- Memory and processes ---
# full ASLR: randomise addresses (hinders exploits)
kernel.randomize_va_space = 2
# hide kernel addresses (/proc, dmesg)
kernel.kptr_restrict = 2
# only root reads the kernel ring buffer
kernel.dmesg_restrict = 1
# a process cannot inspect another one at will
kernel.yama.ptrace_scope = 1
# no eBPF for unprivileged users
kernel.unprivileged_bpf_disabled = 1
# prevent loading another kernel at runtime
kernel.kexec_load_disabled = 1

# --- Filesystem ---
# defence against symlink attacks in shared dirs
fs.protected_symlinks = 1
fs.protected_hardlinks = 1
# SUID processes do not produce core dumps (secret leaks)
fs.suid_dumpable = 0
```

The comments are on their own lines because the format has no end-of-line comments: they would end up inside the value. After
`sysctl --system`, always read the parameters back.

Each one closes a door: `rp_filter` and `accept_redirects=0` hinder spoofing and MITM;
`randomize_va_space=2` (ASLR) makes memory exploits much harder; `ptrace_scope=1`
stops a compromised process from inspecting another's memory (e.g. to steal secrets);
`protected_symlinks` neutralises a classic class of attacks in world-writable directories like
`/tmp`.

## Blocking useless kernel modules

Every loadable kernel module is code running in the most privileged context. Modules for exotic protocols or
filesystems you don't use are pointless attack surface: you can blacklist them.

```text {hl_lines=[3,4]}
# /etc/modprobe.d/blacklist-hardening.conf
# rare and historically buggy network protocols
install dccp /bin/true
install sctp /bin/true
# DMA interfaces = risk with physical access
install firewire-core /bin/true
# ONLY if you don't need USB sticks (e.g. servers)
install usb-storage /bin/true
```

`install <modulo> /bin/true` makes an attempt to load the module do nothing. Useful for
obsolete protocols (dccp, sctp, rds) that have had CVEs and that almost nobody uses.

## Verifying

```bash
sysctl -a 2>/dev/null | grep -E 'randomize_va_space|rp_filter|ptrace_scope'
lsmod                              # currently loaded modules
```

## Conclusion

A hardening sysctl file (anti-spoofing, full ASLR, restrictions on ptrace/dmesg, symlink
protection) plus the blacklist of useless modules harden the deepest layer of the system at
almost no cost. We have covered the whole stack, from accounts to the kernel; what remains is to make all
of it **repeatable and verifiable** instead of manual. That is the [CIS Benchmark and
automation]({{< relref "post/cis-benchmark-e-automazione" >}}), the chapter that closes the series.
