---
title: "Sandboxing services with systemd"
description: "systemd can lock a service inside a solid cage with a few lines in the unit: read-only filesystem, no new privileges, hidden homes, zeroed capabilities, filtered syscalls. It is the most underrated defence in depth on Linux: if the service gets compromised, the attacker finds a fence, not the system. The directives that matter, with analyze-security."
slug: "systemd-hardening-servizi"
date: 2026-03-10T09:00:00+01:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - Linux
    - Hardening
    - systemd
keywords:
    - systemd hardening
    - ProtectSystem
    - NoNewPrivileges
    - seccomp
image: "cover-en.jpg"
toc: true
links:
  - title: "man 5 systemd.exec"
    description: "All the sandboxing directives for services."
    website: https://man7.org/linux/man-pages/man5/systemd.exec.5.html
  - title: "systemd — Security features"
    description: "Overview of the service isolation features."
    website: https://0pointer.net/blog/dynamic-users-with-systemd.html
---

## Why it matters

A compromised non-root service is less serious than a root one, but it can still read data, write
where it shouldn't, open connections, attempt escalation. Defence in depth says: assume the
service *will* be breached, and limit what it can do then. For this, systemd offers one of the easiest
sandboxes to switch on in all of Linux: **a few lines in the unit** put the process inside a fence of
filesystem, privileges and syscalls. And yet it is among the least used features. Let's fix that.

## Measure first: systemd-analyze security

systemd gives you an exposure score for every service. Start here to know where to act.

```bash
systemd-analyze security                      # ranks ALL services by exposure
systemd-analyze security nginx.service        # detail: which protections are missing
# Overall exposure level: 8.6 UNSAFE  →  the goal is to bring it towards "OK/GOOD"
```

## The directives that matter

They go in the `[Service]` block, ideally through a drop-in (`systemctl edit myapp.service`) so you don't
touch the original unit.

```text {hl_lines=[4,6,8,14,20]}
# systemctl edit myapp.service  → creates override.conf
[Service]
# the process and its children can NOT acquire new privileges (blocks SUID/escalation)
NoNewPrivileges=true
# the whole filesystem read-only...
ProtectSystem=strict
# ...except the paths you declare explicitly
ReadWritePaths=/var/lib/myapp
# /home, /root, /run/user invisible to the service
ProtectHome=true
# private, separate /tmp (no attacks through shared temporary files)
PrivateTmp=true
# no access to physical devices
PrivateDevices=true
# zero all capabilities (see ch. 16)
CapabilityBoundingSet=
# only IP networking and local sockets (also needed for logs), no AF_NETLINK etc.
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
# allow only the typical syscalls of a service (seccomp)
SystemCallFilter=@system-service
```

A warning that avoids nasty surprises: in units, comments go on **their own line**. A `# commento` at the end
of a line becomes part of the value, and systemd **ignores the directive**, leaving only a warning in the log. The service starts,
but without that protection. `systemd-analyze verify myapp.service` reports it.

Each one closes a category of abuse: `NoNewPrivileges` switches off the SUID trick; `ProtectSystem=strict`
makes it impossible to write system binaries; `PrivateTmp` isolates temporary files; `SystemCallFilter`
blocks whole families of syscalls (e.g. those for loading kernel modules) that a normal service never
uses.

## A complete example

```text {hl_lines=[8,9,10,11,12,13]}
# /etc/systemd/system/myapp.service
[Service]
ExecStart=/usr/local/bin/myapp
User=myapp
Group=myapp
# --- sandbox ---
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
PrivateDevices=true
ReadWritePaths=/var/lib/myapp
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
CapabilityBoundingSet=
SystemCallFilter=@system-service
SystemCallArchitectures=native
LockPersonality=true
# no memory that is writable and executable at the same time (hinders exploits)
MemoryDenyWriteExecute=true
```

`MemoryDenyWriteExecute` is incompatible with programs that generate code while running, such as Node.js and Java: remove it
there.

`DynamicUser=true` is a bonus: it runs the service under an *ephemeral* user created on the fly and destroyed
on stop. No accounts to manage, maximum isolation (use it only with services that don't need
a stable UID).

## Apply and verify

```bash
systemctl daemon-reload
systemctl restart myapp.service
systemd-analyze security myapp.service     # the score must have improved
journalctl -u myapp -e                      # check that nothing broke
```

The practical risk: a directive that is too tight stops the service from working (e.g. it can't
write where it needs to). Proceed step by step, watching the logs: if the service complains about a
path, add it to `ReadWritePaths`; if about a denied syscall, loosen the filter.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if the service already runs under a dedicated unprivileged user, isn't it isolated enough? What does all this sandboxing really add, apart from the risk of breaking it?</summary>
<p>Running under a dedicated user is the first and most important layer, but it only protects along one axis,
DAC permissions, and leaves many others open that sandboxing closes. Think about what a compromised
service running as the unprivileged user <code>myapp</code>, with no sandbox, can do: it can read every
file readable by "others" on the system (and there are many: /etc/passwd, configurations, logs, other
apps' code), it can write files into /tmp that other processes read (temporary file attacks), it can try
to exploit a SUID binary to climb to root, it can open outbound network connections to
exfiltrate or download a second stage, it can read user homes if permissions allow it,
it can try exotic syscalls to exploit kernel vulnerabilities. The dedicated user stops none of
this, because these are all actions a normal user <em>can</em> do. systemd sandboxing
closes each of these roads: <code>ProtectSystem=strict</code> + <code>ReadWritePaths</code> reduces
the filesystem to read-only except its own folder, so it writes nowhere else;
<code>ProtectHome</code> hides the homes; <code>PrivateTmp</code> gives it a separate /tmp, neutralising
attacks through temporary files; <code>NoNewPrivileges</code> makes any SUID useless, closing the
escalation path; <code>SystemCallFilter</code> takes away syscalls it would never use, reducing the
exploitable kernel surface; <code>RestrictAddressFamilies</code> limits socket types. Each
directive turns "what an attacker could do from inside that service" into a much smaller
fence. On the risk of breaking it: it is real but manageable. You proceed step by step watching the logs, and the
<code>systemd-analyze security</code> score guides you. The cost is a few minutes of tuning once; the
benefit is that a compromise of the service stays confined instead of becoming a foothold in the
system. This is exactly the point of defence in depth: not one wall, but many fences.</p>
</details>
{{< /rawhtml >}}

## Conclusion

With a handful of directives (`NoNewPrivileges`, `ProtectSystem`, `PrivateTmp`, zeroed capabilities,
seccomp filter) systemd puts every service in a cage, and `systemd-analyze security` measures
progress. It is almost free defence in depth. Services, though, are also processes that consume
resources: the next line of defence concerns [processes, resources and
cgroups]({{< relref "post/processi-e-risorse-cgroups" >}}).
