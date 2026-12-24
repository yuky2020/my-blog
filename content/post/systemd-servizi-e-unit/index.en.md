---
title: "systemd: services and units"
description: "systemd decides what starts at boot and what stays listening: every extra service is extra attack surface. Understanding units, enable/disable/mask and how to read state is the prerequisite for reducing what runs and, in the next chapter, for caging it. The commands that matter for hardening."
slug: "systemd-servizi-e-unit"
date: 2026-03-03T09:00:00+01:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - Linux
    - Hardening
    - systemd
keywords:
    - systemd
    - unit file
    - systemctl
    - disable mask
image: "cover-en.jpg"
toc: true
links:
  - title: "man 1 systemctl"
    description: "The command to control the state of the system and its services."
    website: https://man7.org/linux/man-pages/man1/systemctl.1.html
  - title: "man 5 systemd.unit"
    description: "Structure and common directives of unit files."
    website: https://man7.org/linux/man-pages/man5/systemd.unit.5.html
---

## Why it matters

Every active service is a potential door: it listens on a socket, runs with certain privileges, has its
own code with its own vulnerabilities. The **minimal surface** principle says: what isn't running can't
be attacked. Before hardening services, you need to *see* them and *turn off the ones you don't
need*. That is the job of systemd, the service manager (and much more) of modern Linux.

## Seeing what runs and what listens

```bash
systemctl list-units --type=service --state=running   # services active NOW
systemctl list-unit-files --state=enabled              # what starts at boot
systemd-analyze blame                                  # what slows down startup (and what's there)
ss -tulpn                                               # listening ports + process (see ch. 12)
```

The question to ask about every entry: *do I really need it?* A web server doesn't need a print
server, a Bluetooth daemon, an mDNS resolver. Every "no" is attack surface removed.

## Anatomy of a unit

A service unit is an `.ini` file. The system ones live in `/usr/lib/systemd/system/`; your
customisations in `/etc/systemd/system/` (which takes precedence).

```text {hl_lines=[6,10]}
# /etc/systemd/system/myapp.service
[Unit]
Description=La mia applicazione
Wants=network-online.target
After=network-online.target

[Service]
ExecStart=/usr/local/bin/myapp --config /etc/myapp.yml
# do NOT run as root: dedicated account (see ch. 2)
User=myapp
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

Two lines weigh on security: `User=myapp` (the service runs with an unprivileged account, not
root) and everything we will add in the next chapter to sandbox it.

## enable, disable, mask

```bash
systemctl stop  cups.service          # stop it now
systemctl disable cups.service        # no longer starts at boot
systemctl mask cups.service           # "locks" it: it cannot be started in any way
```

The difference that matters: **disable** removes automatic startup but something can still start it (a
dependency, a socket). **mask** creates a link to `/dev/null`: the service is *impossible* to start
until you unlock it with `unmask`. For services you really want out of the game, `mask` is the safe choice.

## Sockets and timers: lazy activation

systemd can keep a service *off* and start it only on the first connection (socket activation), or
on a schedule (timer, the modern replacement for cron). On the security side: a service activated on demand
is not a process running and waiting to be attacked for useless hours.

```bash
systemctl list-timers                 # scheduled jobs (instead of crontab)
systemctl list-sockets
```

## The hardening reflex

```text {hl_lines=[1,3]}
Checklist for every service:
  1. needed? NO  → stop + disable + mask
  2. needed? YES → does it run from a dedicated account (User=), not root?
  3. needed? YES → is it sandboxed? (next chapter)
  4. needed? YES → does it listen only where it should? (0.0.0.0 vs 127.0.0.1 → ch. 12)
```

## Conclusion

See the services, turn off and `mask` the useless ones, run the rest from dedicated accounts: that is how you
reduce the surface before even hardening. But the services that *must* stay active need to be caged,
because even a non-root service can do damage if compromised. systemd offers powerful and underrated
sandboxing: it's the [next chapter]({{< relref "post/systemd-hardening-servizi" >}}).
