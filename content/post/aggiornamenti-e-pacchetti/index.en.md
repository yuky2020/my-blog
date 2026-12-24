---
title: "Updates and package management"
description: "Unpatched known vulnerabilities are the most mundane and most common cause of compromise. Keeping the system updated, ideally automatically for security patches, and trusting only signed repositories is basic security maintenance. unattended-upgrades, dnf-automatic, GPG package verification, and why timely patches are worth more than many sophisticated controls."
slug: "aggiornamenti-e-pacchetti"
date: 2026-04-07T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - Linux
    - Hardening
    - Patch Management
keywords:
    - unattended-upgrades
    - dnf-automatic
    - patch management
    - signed repositories
image: "cover-en.jpg"
toc: true
links:
  - title: "Debian - UnattendedUpgrades"
    description: "Automatic installation of security updates on Debian/Ubuntu."
    website: https://wiki.debian.org/UnattendedUpgrades
  - title: "Fedora - dnf-automatic"
    description: "Automatic updates on dnf-based distributions."
    website: https://dnf.readthedocs.io/en/latest/automatic.html
---

## Why it matters

Most compromises do not rely on brilliant zero-day exploits: they exploit **known vulnerabilities with a patch already available**, on systems that were never updated. It is the most mundane and most effective attack there is, because exploits for public CVEs circulate freely and automated scanners specifically hunt for old versions. Keeping the system updated is, on its own, more effective than many sophisticated controls, and it is often neglected because it feels "boring". The goal is to make security updates *automatic and reliable*.

## Automatic security patches

**Debian/Ubuntu**: `unattended-upgrades` installs security updates on its own:

```bash
apt install unattended-upgrades
dpkg-reconfigure -plow unattended-upgrades   # enable
```

```text {hl_lines=[2,5]}
# /etc/apt/apt.conf.d/50unattended-upgrades
Unattended-Upgrade::Origins-Pattern {
    "origin=Debian,codename=${distro_codename},label=Debian-Security";
};
Unattended-Upgrade::Automatic-Reboot "false";   # true only if you are ready for overnight reboots
Unattended-Upgrade::Automatic-Reboot-Time "03:30";
```

**Fedora/RHEL**: `dnf-automatic`:

```text {hl_lines=[2,4]}
# /etc/dnf/automatic.conf
[commands]
# security updates only
upgrade_type = security
# actually apply them (do not just download)
apply_updates = yes
```
```bash
systemctl enable --now dnf-automatic.timer     # with DNF5 (recent Fedora): dnf5-automatic.timer
```

## Trusting repositories: GPG

An update is only safe if it comes from a trusted source. Package managers verify the **GPG signature** of repositories and packages: if the signature does not match, the package is rejected. This protects you against a compromised mirror or a man-in-the-middle trying to serve tampered packages.

```bash
ls /etc/apt/trusted.gpg.d/ /etc/apt/keyrings/ /usr/share/keyrings/   # keys (Debian/Ubuntu)
rpm -q gpg-pubkey --qf '%{SUMMARY}\n'                  # trusted keys (RHEL/Fedora)
```

Older guides use `apt-key`: it has been removed from recent releases. Today, a third-party repository's key goes in `/etc/apt/keyrings/` and is bound to that single repository with `signed-by=`, so it cannot sign packages from any other source.

The rule: **do not add third-party repositories without their GPG key**, and be wary of instructions that disable signature verification (`[trusted=yes]`, `gpgcheck=0`), since you are telling the system to trust blindly.

## Knowing what is vulnerable

```bash
# Debian/Ubuntu: pending security updates
apt list --upgradable 2>/dev/null | grep -i security
# RHEL/Fedora: list of CVEs with available patches
dnf updateinfo list security
# which packages are installed and since when
dpkg -l | wc -l ; rpm -qa | wc -l
```

## Also trim what is installed

Less installed software = fewer possible vulnerabilities = less to update. Removing packages you do not need (compilers on a production server, miscellaneous clients, debugging tools) is just as much hardening as patching.

```bash
apt autoremove --purge       # remove orphaned dependencies
# review manually installed packages and remove what you do not use
```

## Conclusion

Automatic security patches, signed repositories with GPG verification, and less installed software: this is the maintenance that closes the single most common path to compromise. Updates protect the running system, but security starts even earlier, at startup: whoever controls boot controls the machine. That is [secure boot and GRUB]({{< relref "post/boot-e-secure-boot" >}}), the next chapter.
