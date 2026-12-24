---
title: "Shrinking the network surface"
description: "A service bound to 0.0.0.0 is exposed to the whole network; the same service on 127.0.0.1 can only be reached locally. Finding out what listens and where, binding internal services to loopback only and understanding the difference is one of the most effective and neglected changes. ss, address binding and the point of 'fewer open ports'."
slug: "superficie-di-rete-servizi"
date: 2026-03-31T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - Networking
keywords:
    - ss command
    - listening ports
    - bind 127.0.0.1
    - network surface
image: "cover-en.jpg"
toc: true
links:
  - title: "man 8 ss"
    description: "The modern tool for inspecting sockets and listening ports."
    website: https://man7.org/linux/man-pages/man8/ss.8.html
  - title: "man 7 socket"
    description: "Socket, address and binding concepts in Linux."
    website: https://man7.org/linux/man-pages/man7/socket.7.html
---

## Why it matters

The [firewall]({{< relref "post/firewall-nftables" >}}) blocks what you don't want reachable, but the
best defence is for the service not to listen where it shouldn't at all. A database, a cache, an internal
admin panel often have no need whatsoever to be reachable from the network: they only have to
talk to processes on the same host. The difference between binding them to `0.0.0.0` (all interfaces)
or to `127.0.0.1` (loopback only) is huge, and it's fixed with one line of configuration.

## Seeing what listens

`ss` (the modern replacement for `netstat`) shows listening sockets, on which address and owned by
which process.

```bash
ss -tulpn
# Netid  State   Local Address:Port    Process
# tcp    LISTEN  0.0.0.0:5432          postgres   ← EXPOSED to the whole network!
# tcp    LISTEN  127.0.0.1:6379        redis      ← local only, good
# tcp    LISTEN  *:443                 nginx      ← public: fine if it's a web server
```

The column to read is **Local Address**:

```text {hl_lines=[2,3]}
0.0.0.0  o  *    → listens on ALL interfaces = reachable from outside
127.0.0.1 / ::1  → listens only on loopback = local processes ONLY
10.0.0.5         → listens on one specific interface (e.g. internal network)
```

A `0.0.0.0` on a service that should be internal is the target to fix.

## Binding to loopback

The fix is in the service's configuration. Typical examples:

```text {hl_lines=[3,7,10]}
# PostgreSQL — postgresql.conf
# instead of '*'
listen_addresses = 'localhost'

# Redis — redis.conf
# instead of 0.0.0.0
bind 127.0.0.1 ::1

# an app that exposes a management port
# start it with --host 127.0.0.1 instead of --host 0.0.0.0
```

In `redis.conf` the comment has to be on its own line: at the end of a line Redis reads it as another address.

After restarting the service, `ss -tulpn` should show `127.0.0.1` in place of `0.0.0.0`. If an
external process still needs to reach it, the right way is not to open it to the world but to expose it through
a reverse proxy or a tunnel, controlling access upstream.

## The complete reasoning

```text {hl_lines=[1,2,3]}
For every listening port, in order:
  1. is the service needed?          NO → turn it off (ch. 8)
  2. does it need to be networked?   NO → bind to 127.0.0.1
  3. does it need to be public?      NO → bind to the internal interface + source firewall
  4. is it really public?            YES → firewall allows it + hardened service
```

This weaves together the three tools: turning off (systemd), binding properly (binding), filtering (nftables). None
of the three covers everything on its own; together they shrink the network surface to the real minimum.

## Checking from outside

The most honest way to know what is exposed is to look *from outside*, as an attacker would:

```bash
# from ANOTHER host (with authorisation!): which ports does it see from outside?
nmap -Pn -p- nome-o-ip-del-server
```

This command only looks at TCP ports. For UDP you need `-sU`, which is much slower.

What `nmap` sees open from outside is your true public network surface. Ideally it matches
the handful of ports you *mean* to publish, and nothing else.

## Conclusion

Find out what listens with `ss`, bind everything internal to loopback, and check from outside:
the network surface shrinks to the minimum with a few binding changes. A secure system also has to be
*kept* secure over time, though: software ages and vulnerabilities surface. Maintenance is
the next topic: [updates and package management]({{< relref "post/aggiornamenti-e-pacchetti" >}}).
