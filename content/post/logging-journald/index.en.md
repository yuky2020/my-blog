---
title: "Logging and journald"
description: "Logs tell you what the system is doing, but only if they are persistent, protected and, ideally, shipped somewhere else: an attacker who gets root deletes local logs to hide. journald, persistent logs, effective queries with journalctl and forwarding to a remote collector so the evidence survives whoever wants to erase it."
slug: "logging-journald"
date: 2026-05-26T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - Logging
keywords:
    - journald
    - journalctl
    - log persistenti
    - log remoti
image: "cover-en.jpg"
toc: true
links:
  - title: "man 1 journalctl"
    description: "Querying the systemd journal."
    website: https://man7.org/linux/man-pages/man1/journalctl.1.html
  - title: "man 5 journald.conf"
    description: "Configuring journal persistence, size and forwarding."
    website: https://man7.org/linux/man-pages/man5/journald.conf.5.html
---

## Why it matters

[auditd]({{< relref "post/auditd" >}}) captures security events; **journald** collects everything
else: messages from services, the kernel, boot, sessions. But a log is only useful if it will be there
when you need it. Two recurring problems: logs are not persistent (they vanish on reboot), or an
attacker who gets root deletes them to hide their tracks. Log tampering is usually one of the first
moves after a compromise. Hardening logging means making them **persistent, protected and out of
reach**.

## Making the journal persistent

By default some systems keep the journal only in memory (lost at reboot). You make it persistent by
writing it to disk:

```text {hl_lines=[2,6,8]}
# /etc/systemd/journald.conf
[Journal]
# writes to /var/log/journal (survives reboots)
Storage=persistent
# cap on the space used
SystemMaxUse=2G
# how long to keep it
MaxRetentionSec=1month
```
```bash
mkdir -p /var/log/journal && systemctl restart systemd-journald
journalctl --disk-usage          # how much the journal takes up
```

## journalctl: querying properly

```bash
journalctl -u sshd -e                      # sshd logs, from the end (Debian/Ubuntu: -u ssh)
journalctl -p err -b                        # errors only, current boot
journalctl --since "2026-05-26 00:00" --until "2026-05-26 12:00"
journalctl _UID=1000                        # everything about a given user
journalctl -f                               # follow in real time (like tail -f)
journalctl -k                               # kernel messages (dmesg)
```

Structured fields (`_UID=`, `_PID=`, `_SYSTEMD_UNIT=`) are journald's advantage over old text files:
you filter on metadata, not with a fragile grep.

## Protecting logs from tampering

*Local* logs are under the control of whoever has root on the machine, so of an attacker who has won.
The defence is to **ship them elsewhere**, to a host the attacker does not control, in real time:

```text {hl_lines=[2,3]}
Options for remote logs (centralisation):
  - systemd-journal-remote/-upload : journald → collector host over HTTPS
  - rsyslog/syslog-ng → a syslog server or a central SIEM
  - append-only on the collector: once shipped, logs are never rewritten
```

The principle is the same as the [immutable audit trail in the cloud]({{< relref
"post/logging-e-audit-trail" >}}): whoever compromises the machine can wipe the local logs, but not the
ones that already reached a separate system. Without remote forwarding, the investigation of a
compromised machine starts from evidence that may already be gone.

## Signals to look for in the logs

```bash
journalctl -u sshd | grep -iE 'failed|invalid user'    # failed SSH attempts
journalctl _COMM=sudo                                   # uses of sudo
journalctl -p warning -b | head                         # recent anomalies
```

These manual greps are fine for an occasional check; at scale, centralised logs feed automatic
detection rules (a SIEM), but that is a topic of its own.

## Conclusion

Make the journal persistent, query it by field with `journalctl`, and above all **forward it to a
remote collector** so it survives whoever wants to erase it: that way logs stay reliable evidence.
Logs and audit say what *happened*; you still need to know whether something *changed* silently, whether
a system binary was replaced. That is [file integrity with AIDE]({{< relref
"post/integrita-file-aide" >}}), the next chapter.
