---
title: "Processes, resources and cgroups"
description: "A runaway or malicious process devouring CPU, memory or the process table can bring a system to its knees: a denial of service from the inside. Reading processes via ps and /proc, imposing limits with cgroups and systemd directives, defending against fork bombs. How to keep track of who consumes what."
slug: "processi-e-risorse-cgroups"
date: 2026-03-17T09:00:00+01:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - Linux
    - Hardening
    - cgroups
keywords:
    - cgroups
    - limiti risorse
    - fork bomb
    - process management
image: "cover-en.jpg"
toc: true
links:
  - title: "man 7 cgroups"
    description: "The kernel mechanism to limit and isolate process resources."
    website: https://man7.org/linux/man-pages/man7/cgroups.7.html
  - title: "man 5 systemd.resource-control"
    description: "systemd directives for CPU, memory and process limits."
    website: https://man7.org/linux/man-pages/man5/systemd.resource-control.5.html
---

## Why it matters

Not all threats come from outside. A process that keeps opening files, a service with a
memory leak, a fork bomb (accidental or deliberate) can exhaust CPU, RAM or the process table and
make the system unusable: a **denial of service from the inside**. Hardening is not just
closing ports: it is also making sure no single process or user can starve the others. The
kernel tool for this is **cgroups**.

## Reading processes

```bash
ps -eo pid,user,%cpu,%mem,rss,comm --sort=-%mem | head   # who uses the most RAM
ps -eo pid,user,nlwp,comm --sort=-nlwp | head            # who has the most threads
top -o %MEM                                              # live view, sorted by memory
# /proc is the truth: every process is a directory
cat /proc/<pid>/status | grep -E 'VmRSS|Threads|Uid'
ls -l /proc/<pid>/fd | wc -l                             # how many open files
```

`/proc` is the kernel's window onto processes: there you read real memory, threads, file descriptors, limits
and even the command line (`/proc/<pid>/cmdline`).

## cgroups: the kernel's limits

**Control groups** (v2 on modern systems) let the kernel cap CPU, memory,
I/O and number of processes for a group. systemd uses them behind the scenes and exposes them as directives: it is
the simplest way to apply them to a service.

```text {hl_lines=[4,6,8,10]}
# systemctl edit myapp.service
[Service]
# beyond this, the process is killed (OOM) before it starves the system
MemoryMax=512M
# "soft" threshold: the kernel slows the process down
MemoryHigh=400M
# at most half a CPU
CPUQuota=50%
# at most 100 processes/threads → a cap on fork bombs
TasksMax=100
```

`TasksMax` is the direct defence against fork bombs: a service that tries to create thousands of processes
hits the ceiling instead of saturating the process table of the whole system.

## Checking the limits in action

```bash
systemctl show myapp.service -p MemoryMax -p TasksMax -p CPUQuotaPerSecUSec
systemd-cgtop                      # live view of consumption PER cgroup/service
cat /sys/fs/cgroup/system.slice/myapp.service/memory.current   # memory used now
```

## Per-user limits, not just per service

For interactive users, limits are set via [pam_limits]({{< relref
"post/autenticazione-pam" >}}) (`/etc/security/limits.conf`), caps on processes and open files per
account, or via systemd slices (`user-<UID>.slice`).

```text {hl_lines=[2]}
# /etc/security/limits.conf — classic per-user anti fork bomb cap
*    hard    nproc    2048
```

## Layered defence

```text {hl_lines=[1,2,3]}
- per-service limits  → MemoryMax/TasksMax/CPUQuota in the units (the most precise)
- per-user limits     → limits.conf / user slice (covers interactive sessions)
- monitoring          → systemd-cgtop + alerts when a cgroup saturates (see logging ch.)
```

## Conclusion

Reading processes via `ps` and `/proc`, and capping them with cgroups (`MemoryMax`, `TasksMax`, `CPUQuota`),
stops a single process, buggy or malicious, from starving the system. So far we have worked
"inside" the machine; now we head out towards the network, where you decide what the world can reach: the
[firewall with nftables]({{< relref "post/firewall-nftables" >}}), next chapter.
