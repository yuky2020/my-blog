---
title: "Secure Boot and GRUB"
description: "Whoever controls the boot process controls the machine: with physical access (or a VM console) someone can enter single-user mode, modify kernel parameters, and bypass defenses. GRUB passwords, Secure Boot, and the chain of trust from UEFI to the kernel. How far this protection reaches, and where it stops."
slug: "boot-e-secure-boot"
date: 2026-04-14T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - Boot
keywords:
    - secure boot
    - grub password
    - single user mode
    - catena di fiducia
image: "cover-en.jpg"
toc: true
links:
  - title: "GRUB Manual — Security"
    description: "Protecting GRUB menu entries and editing with a password."
    website: https://www.gnu.org/software/grub/manual/grub/grub.html#Security
  - title: "Debian — SecureBoot"
    description: "How Secure Boot works on Linux and the signature chain."
    website: https://wiki.debian.org/SecureBoot
---

## Why it matters

All the defenses we have looked at so far assume a system that is *already booted* and intact. Yet the boot process
itself is a target: anyone with console access (physically, or via a VM/IPMI console)
can interrupt GRUB, append `init=/bin/bash` to the kernel parameters, and get a root shell
*with no password*, bypassing login, SSH, and PAM. Boot security closes that door and establishes
a **chain of trust** from firmware to kernel.

## The threat: a root shell at boot

From the GRUB menu, pressing `e` lets you edit boot parameters. Adding `init=/bin/bash` or
`systemd.unit=rescue.target` can drop you into a privileged shell before any protections start. That is
why, with console access, a system that is unprotected at boot is already lost.

```text {hl_lines=[2]}
# what an attacker appends to the 'linux ...' line in the GRUB menu:
init=/bin/bash          # the kernel starts a shell instead of systemd → root without login
```

## GRUB password

Protecting *editing* of menu entries and rescue mode with a password prevents this bypass.

```bash
grub-mkpasswd-pbkdf2        # generates a hash: grub.pbkdf2.sha512.10000.XXXX...
```

```text {hl_lines=[2,3,5]}
# /etc/grub.d/40_custom
set superusers="admin"
password_pbkdf2 admin grub.pbkdf2.sha512.10000.XXXX...
# WARNING: like this, the password is also required for NORMAL boot. A server won't reboot unattended.
# to leave normal boot passwordless while protecting EDITING:
#   add --unrestricted to the generated menu entries
```
```bash
update-grub     # Debian/Ubuntu    (grub2-mkconfig -o /boot/grub2/grub.cfg on RHEL)
```

On RHEL and Fedora it is simpler: `grub2-setpassword` protects edits only.

The typical trade-off: normal boot asks for no password (the server comes back up on its own after a
reboot), while *editing* parameters or entering rescue mode does.

## Secure Boot: the chain of trust

**Secure Boot** (UEFI) verifies the cryptographic signature of each link in the boot chain: the firmware
verifies the bootloader (shim/GRUB), which verifies the kernel, which verifies modules. If a component is not
signed by a trusted key, it does not run. This protects against **bootkits** and tampered kernels or bootloaders.

```bash
mokutil --sb-state            # Secure Boot enabled / disabled
bootctl status                # UEFI boot and firmware status
```

On Linux, this works through a Microsoft-signed `shim` (whose key is baked into firmware) that in turn
verifies the distribution's bootloader. You can also enroll your *own* keys (MOK) to sign custom kernel
modules.

## How far it goes (and where it stops)

```text {hl_lines=[1,4]}
Protects against: console/GRUB bypass, bootkits, tampered kernels/bootloaders
Does NOT protect on its own: unencrypted disks pulled and read on another machine
  → for that you need disk encryption (next chapter)
  the initramfs, which is usually NOT signed (only when packaged inside a signed UKI)
Requires: protected physical/console access; on cloud/VMs, depends on the provider's controls
```

Secure Boot checks that the software *starting up* is trusted, but it does not protect **data at rest**: anyone who
pulls the drive and reads it elsewhere bypasses everything. That is the natural bridge to the next topic.

## Conclusion

A GRUB password against console bypasses and Secure Boot for the boot software's chain of trust
shut down boot-time attacks, but they do not protect data on a removed disk. For that you need to make
the disk itself unreadable: [disk encryption with LUKS]({{< relref "post/cifratura-dischi-luks" >}}),
next chapter.
