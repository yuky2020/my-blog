---
title: "Auditing with auditd"
description: "auditd logs at the kernel level who did what: access to sensitive files, command execution, configuration changes, and syscall usage. It is the system's black box, essential for investigations and many compliance standards. Useful audit rules, how to query logs with ausearch and aureport, and what is worth watching."
slug: "auditd"
date: 2026-05-19T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - Auditing
keywords:
    - auditd
    - audit rules
    - ausearch
    - audit linux
image: "cover-en.jpg"
toc: true
links:
  - title: "man 8 auditd"
    description: "The Linux kernel audit daemon."
    website: https://man7.org/linux/man-pages/man8/auditd.8.html
  - title: "man 7 audit.rules"
    description: "Audit rules syntax."
    website: https://man7.org/linux/man-pages/man8/auditctl.8.html
---

## Why it matters

A system you don't observe is a system you know nothing about: you can't spot a compromise,
nor reconstruct what happened afterwards. **auditd** is Linux's black box. It records security events
at the kernel level: who read a sensitive file, who ran a command, who changed the configuration,
which syscalls were invoked. It is essential for forensic investigations and required by many
standards (PCI DSS, CIS). Unlike plain application logging, it operates *below* the applications,
making it hard to bypass.

## How it works

The kernel generates events according to the **rules** you load; `auditd` writes them to
`/var/log/audit/audit.log`. Rules can monitor *files* (watches) or *syscalls* (with filters).

```bash
auditctl -s                 # audit subsystem status
auditctl -l                 # currently loaded rules
```

## Useful rules

They go in `/etc/audit/rules.d/*.rules` (loaded at boot). Two families:

```text {hl_lines=[4,7,12,14]}
# --- WATCHES on sensitive files (-w path -p permissions -k label) ---
# -p: r=read w=write x=exec a=attribute change ; -k: key to find them later
# account changes
-w /etc/passwd    -p wa -k identita
-w /etc/shadow    -p wa -k identita
# anyone touching sudo rules
-w /etc/sudoers   -p wa -k escalation
-w /etc/sudoers.d -p wa -k escalation
-w /etc/ssh/sshd_config -p wa -k sshd

# --- SYSCALLS (-a action,filter -S syscall) ---
# commands run as root: BEFORE the general rule
-a always,exit -F arch=b64 -F euid=0 -S execve -k root_cmds
# every other command executed
-a always,exit -F arch=b64 -S execve -k exec
-a always,exit -F arch=b64 -S mount -S umount2 -k mount
```

Two rules for writing these. Comments go on their own lines. And order matters: for every call, the **first** matching
rule wins, so the more specific one goes first. Also add the same lines with `arch=b32`, otherwise a
32-bit program slips past unnoticed.

The **watches** on `/etc/passwd`, `/etc/shadow`, and `/etc/sudoers` catch the exact changes an
attacker makes to establish persistence (creating an account, granting themselves sudo). The rule on `execve` logs every
command executed, which is priceless during an investigation.

```bash
augenrules --load       # load rules from rules.d
auditctl -e 2           # makes the configuration IMMUTABLE until reboot (1=on, 2=locked)
```

Run by hand, `-e 2` only lasts until a reboot. To make it persistent, write it as the **last** line of the last file, for
example `/etc/audit/rules.d/99-finalize.rules`.

`-e 2` matters: it locks the rules until the next reboot, so an attacker can't disable
auditing on the fly to cover their tracks.

## Querying the logs

```bash
# all events with a given key
ausearch -k identita -ts today
ausearch -k escalation -i          # -i = interpret UID/syscall into human-readable form
# who ran what as root, today
ausearch -k root_cmds -ts today -i
# summary reports
aureport --summary
aureport -au                       # authentication attempts
aureport -x --summary              # most-used executables
```

**Keys** (`-k`) are the usability trick: you label rules by topic and then filter
events by topic, without grepping by hand through a massive log.

## Watch the volume

auditd can generate a lot of events: the `execve` rule on a busy system produces plenty of noise. You
have to strike a balance (watch the *truly* sensitive files and root commands, not everything) and handle
rotation and disk space (`max_log_file`, `space_left_action` in `/etc/audit/auditd.conf`), ideally forwarding
the logs to an external collector (next chapter).

## Conclusion

auditd records at the kernel level who touches sensitive files and who runs commands, in a way that is hard
to bypass (immutable rules with `-e 2`) and queryable by key with `ausearch`/`aureport`: the
black box for investigations and compliance. auditd specializes in security events; the rest of the
system logs (services, kernel, boot) go through journald, the [next chapter]({{< relref
"post/logging-journald" >}}).
