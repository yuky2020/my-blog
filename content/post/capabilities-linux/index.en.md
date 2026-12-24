---
title: "Capabilities: beyond all-or-nothing root"
description: "Historically, root could do everything and a normal user almost nothing, with no middle ground. Capabilities split root's powers into separate permissions so a program can get only what it needs, such as binding a low port, without being root. How to read them, assign them to files instead of SUID, and drop them in services."
slug: "capabilities-linux"
date: 2026-04-28T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - Capabilities
keywords:
    - linux capabilities
    - setcap getcap
    - CAP_NET_BIND_SERVICE
    - privilegi granulari
image: "cover-en.jpg"
toc: true
links:
  - title: "man 7 capabilities"
    description: "The complete list of capabilities and what they mean."
    website: https://man7.org/linux/man-pages/man7/capabilities.7.html
  - title: "man 8 setcap"
    description: "Assign capabilities to an executable."
    website: https://man7.org/linux/man-pages/man8/setcap.8.html
---

## Why it matters

In the classic model there were only two states: root (can do anything) or non-root (almost nothing).
That created a problem: a program that needed *just one* root power, like binding port 80 (which is
reserved for root), had to run *entirely* as root, with all of its powers. **Capabilities** split
root's omnipotence into ~40 separate permissions, so you can grant *exactly* what is needed. It is
[least privilege]({{< relref "post/principio-minimo-privilegio" >}}) applied to kernel powers.

## Some key capabilities

```text {hl_lines=[2,5]}
CAP_NET_BIND_SERVICE  → bind ports below 1024 (e.g. 80, 443) without being root
CAP_NET_ADMIN         → configure networking (interfaces, firewall)
CAP_SYS_ADMIN         → "the new root": huge and dangerous, avoid it like the plague
CAP_DAC_OVERRIDE      → bypass file permissions (almost root on files)
CAP_CHOWN             → change file ownership
CAP_SYS_PTRACE        → inspect/modify other processes (debugging, but also attacks)
```

`CAP_SYS_ADMIN` is notorious as "the new root": it grants so much that handing it out is almost
equivalent to giving away root. Be wary of it.

## Reading and assigning file capabilities

Capabilities can be attached to an executable (**file capabilities**): the program receives them at
execution time without being SUID-root. This is the modern, safer alternative to [SUID]({{< relref
"post/permessi-speciali-suid-sgid" >}}).

```bash
getcap -r /usr/bin 2>/dev/null         # list binaries with assigned capabilities
# e.g.: /usr/bin/ping = cap_net_raw+ep ← ping is no longer SUID-root, it only has this capability

# grant an app permission to bind port 80, without making it root or SUID
setcap 'cap_net_bind_service=+ep' /usr/local/bin/myapp
getcap /usr/local/bin/myapp            # verify
setcap -r /usr/local/bin/myapp         # remove all capabilities
```

The `+ep` means *effective* + *permitted*: the capability is active on startup. Why is this better
than SUID? Because `myapp` *only* gets the ability to bind low ports, not full root: if it gets
compromised, the attacker does not inherit omnipotence.

## Dropping capabilities in services

In [systemd sandboxing]({{< relref "post/systemd-hardening-servizi" >}}) we saw
`CapabilityBoundingSet=`. Here the circle closes: you start from zero and grant only the bare
minimum.

```text {hl_lines=[3,5]}
# in the service unit
# the service can ONLY bind low ports
CapabilityBoundingSet=CAP_NET_BIND_SERVICE
# and receives them on startup, without being root
AmbientCapabilities=CAP_NET_BIND_SERVICE
# every other root power is blocked, even if it runs as root
```

That way a web server can bind to port 443 while having every other power stripped: if compromised,
it cannot load kernel modules, cannot bypass file permissions, and cannot administer the network.

## Checking a process's capabilities

```bash
grep Cap /proc/<pid>/status            # capability bitmasks of the process
getpcaps <pid>                         # human-readable version
capsh --decode=0000000000003000        # decode a bitmask into names
```

## Conclusion

Capabilities turn all-or-nothing root into a set of permissions you can grant one by one: a binary
gets only `CAP_NET_BIND_SERVICE` instead of full root, and a service clears its bounding set and
receives only what it needs. It is least privilege at the kernel level. Still, capabilities and
permissions remain *discretionary*; for a policy that not even root or the file owner can bypass,
you need **mandatory** access control: [SELinux]({{< relref "post/selinux" >}}), next chapter.
