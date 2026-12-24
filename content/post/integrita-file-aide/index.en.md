---
title: "File integrity with AIDE"
description: "One of an attacker's classic moves is replacing a system binary or adding a backdoor: silent changes that no application log will tell you about. AIDE takes a cryptographic snapshot of critical files and reports any deviation. How to build the baseline, how to check it, and why the reference database has to be kept safe."
slug: "integrita-file-aide"
date: 2026-06-02T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - Integrity
keywords:
    - AIDE
    - file integrity monitoring
    - baseline
    - rootkit
image: "cover-en.jpg"
toc: true
links:
  - title: "AIDE — Advanced Intrusion Detection Environment"
    description: "Documentation for the file integrity checking tool."
    website: https://aide.github.io/
---

## Why it matters

After getting access, an attacker often wants to *stay* and *hide*: they replace a system
binary with a backdoored version, add an SSH key to an `authorized_keys`, edit a
configuration file, plant a rootkit. These are silent changes: no application log
reports them, the files look normal. **File integrity monitoring** answers a question no
other tool asks: *is this file still what I expect, or has it been changed?* **AIDE** does it
by comparing the current state with a cryptographic **baseline**.

## How it works

For every watched file, AIDE computes a fingerprint (hash plus attributes: permissions, owner, size,
timestamps) and saves it in a **reference database**. On every later check it recomputes and
compares: any deviation (a changed binary, a loosened permission, a new file in a
system path) is reported.

```mermaid
flowchart LR
    B["Baseline:<br/>hashes of clean files"] --> C{Periodic<br/>comparison}
    S[Current state<br/>of the files] --> C
    C -->|identical| OK[No alarm]
    C -->|differences| AL[Report: what was<br/>changed/added/removed]
    style AL fill:#fde2e4,stroke:#e63946
```

## Baseline and checks

```bash
apt install aide          # or: dnf install aide
# 1. define WHAT to watch in /etc/aide/aide.conf (binaries, /etc, boot, ...)
# 2. create the baseline on a system you consider CLEAN (e.g. freshly installed and hardened)
aideinit                  # Debian/Ubuntu     (aide --init on other distros)
mv /var/lib/aide/aide.db.new /var/lib/aide/aide.db

# 3. periodic check: compare the current state with the baseline
aide --check              # on Debian/Ubuntu: aide --config /etc/aide/aide.conf --check
# AIDE found differences between database and filesystem!!
# changed: /usr/bin/ssh    ← a modified system binary = red alert
```

What to watch: binaries (`/usr/bin`, `/usr/sbin`, `/bin`, `/sbin`), `/etc`, boot files, kernel
modules. What to *exclude*: directories that legitimately change all the time (`/var/log`, `/proc`,
caches), otherwise every report is full of noise.

## The critical point: protecting the baseline

The reference database is the Achilles heel: if an attacker can modify it, they update the
baseline after planting the backdoor and AIDE reports nothing any more. So the baseline has to be kept
**out of reach**.

```text {hl_lines=[2,3,4]}
Protecting the AIDE database:
  - copy it to read-only media or a separate host after every legitimate update
  - sign it / verify its hash from a trusted source
  - run the check from a context the attacker does not control, if possible
  - update the baseline ONLY after known legitimate changes (e.g. after updates)
```

## Automating and telling noise apart

A scheduled AIDE check (systemd timer or cron) sends a periodic report. The challenge is telling
**legitimate** changes (a package update changes many binaries, all normal) from
**suspicious** ones. The order matters: first a **check**, then the package
update, then the new baseline. If you regenerate the baseline without checking first, you also bake in any
backdoor, and from that moment AIDE considers it normal.

## Conclusion

AIDE takes a cryptographic snapshot of critical files and reports every deviation (replaced binaries,
backdoors, loosened permissions), provided the baseline is kept safe and updated only after
legitimate changes. So far we have protected the "flat" system; the next chapters look
at isolation and the kernel. First up: [namespaces and isolation]({{< relref
"post/namespaces-e-isolamento" >}}), the foundation of containers.
