---
title: "AppArmor"
description: "AppArmor is Linux's other mandatory access control, common on Ubuntu and SUSE: it confines programs with profiles based on file paths, more readable than SELinux labels. Profiles in enforce or complain mode, how to read, write and tune them. When to prefer it and how it differs from SELinux."
slug: "apparmor"
date: 2026-05-12T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - AppArmor
    - MAC
keywords:
    - AppArmor
    - mandatory access control
    - profili apparmor
    - aa-enforce
image: "cover-en.jpg"
toc: true
links:
  - title: "AppArmor Wiki"
    description: "Official AppArmor documentation, profiles and tools."
    website: https://gitlab.com/apparmor/apparmor/-/wikis/home
  - title: "Ubuntu — AppArmor"
    description: "Guide to using AppArmor on Ubuntu distributions."
    website: https://ubuntu.com/server/docs/security-apparmor
---

## Why it matters

[SELinux]({{< relref "post/selinux" >}}) is extremely powerful but uses labels and types, which many
people find hard going. **AppArmor** aims at the same goal, mandatory access control that confines
programs, with a different model: **path-based profiles**. A profile says, in a readable text file,
"this program can read here, write there, use these capabilities, and nothing else". It is the default
MAC on Ubuntu and SUSE, and it is often quicker to understand and to write.

## The state of the profiles

```bash
aa-status            # which profiles are loaded and in which mode
# apparmor module is loaded.
# 30 profiles are in enforce mode.
#    /usr/sbin/nginx ...
# 5 profiles are in complain mode.
```

Like SELinux, it has two operating modes per profile:

```text {hl_lines=[2,3]}
enforce   → applies the profile: whatever is not allowed gets blocked (production)
complain  → does not block, but LOGS violations → to tune a new profile
```

```bash
aa-enforce /etc/apparmor.d/usr.sbin.nginx    # put a profile in enforce
aa-complain /etc/apparmor.d/usr.sbin.nginx   # put it in complain (diagnosis)
```

## Reading a profile

Profiles live in `/etc/apparmor.d/`. The syntax is explicit and readable:

```text {hl_lines=[5,6,8]}
#include <tunables/global>
/usr/local/bin/myapp {
  #include <abstractions/base>
  /usr/local/bin/myapp mr,              # the program itself
  capability net_bind_service,          # can open low ports
  /etc/myapp/** r,                      # reads its config
  /var/lib/myapp/** rw,                 # reads and writes its data
  /var/log/myapp/app.log w,             # writes its log
  network inet stream,                  # TCP sockets
  # everything not listed is DENIED
}
```

The philosophy is the same as [least privilege]({{< relref "post/principio-minimo-privilegio" >}}):
you list what is allowed, everything else is forbidden. If `myapp` is compromised, it cannot read
`/etc/shadow` or write outside its directories: that is not in the profile.

## Tuning a new profile

AppArmor has tools that *generate* the profile by watching the application run:

```bash
aa-genprof /usr/local/bin/myapp     # start guided generation: use the app, then confirm the accesses
aa-logprof                          # reviews the logs and proposes adding the observed accesses to the profile
```

The typical flow: put the profile in `complain`, use the application normally, then `aa-logprof`
reads what it did and asks you which accesses to allow. You confirm only the legitimate ones and switch
to `enforce`.

## SELinux or AppArmor?

```text {hl_lines=[1,2]}
AppArmor  → per-path profiles, readable, quick to write; default on Ubuntu/SUSE
SELinux   → labels/types, more granular and strict; default on RHEL/Fedora/Android
```

You don't really choose: usually **you use the one from your distribution** (they are alternatives, you
don't install them together). The principle is identical, a mandatory policy that confines programs
beyond DAC, and the golden rule applies to both: when you hit a problem, **switch to complain/permissive
and diagnose, don't disable**.

## Conclusion

AppArmor confines programs with readable path-based profiles, in enforce or complain mode, with tools
that generate them by watching the app: the same MAC as SELinux with different ergonomics. Confinement
and controls are in place; but a secure system is also an *observed* system. On to monitoring:
[auditing with auditd]({{< relref "post/auditd" >}}), next chapter.
