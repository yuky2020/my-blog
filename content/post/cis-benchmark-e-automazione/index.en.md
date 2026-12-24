---
title: "CIS Benchmarks and automation"
description: "Hardening a machine once by hand does not scale and does not last: systems change, new ones get added, and configurations drift. CIS Benchmarks give you a shared, verifiable list of controls, and tools like Lynis and Ansible turn it into something measurable and repeatable. How to move from artisanal hardening to systematic hardening. The closing chapter of the series."
slug: "cis-benchmark-e-automazione"
date: 2026-06-23T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - Linux
    - Hardening
    - CIS
    - Automation
keywords:
    - CIS benchmark
    - lynis
    - ansible hardening
    - hardening automatico
image: "cover-en.jpg"
toc: true
links:
  - title: "CIS Benchmarks"
    description: "Secure configuration benchmarks for Linux and other systems."
    website: https://www.cisecurity.org/cis-benchmarks
  - title: "Lynis"
    description: "Open-source auditing and hardening tool for Unix/Linux systems."
    website: https://cisofy.com/lynis/
---

## Why it matters

Every previous chapter describes controls. Applying them *by hand, once, on a single machine*
is not enough in the real world. Systems multiply, configurations **drift** over time (someone
changes something "on the fly"), and without a method you have no idea whether machine number 20 is
hardened the same way as the first one.
You need three things: a **shared list** of what to do, a way to **measure** how close you are, and
a way to **apply it repeatably**. Those are, respectively, the CIS Benchmarks, auditing scanners,
and automation.

## CIS Benchmarks: the shared list

The **CIS Benchmarks** are detailed documents maintained by the Center for Internet Security that list
hundreds of hardening controls for each system (Ubuntu, RHEL, Debian...), each with its
rationale, how to check it, and how to apply it. The value is simple: you do not have to *invent* the
list or risk forgetting something. You start from a recognized reference and adapt it to your context.
Many of the topics in this series (`/etc/shadow` permissions, SSH, sysctl, auditd...) are CIS controls.

```text {hl_lines=[2,3]}
Struttura tipica di un controllo CIS:
  - Livello 1: hardening di base, basso impatto sull'operatività
  - Livello 2: più restrittivo, per ambienti ad alta sicurezza (può rompere qualcosa)
  → scegli il livello in base al contesto; non tutto va applicato ovunque
```

## Measuring: Lynis

**Lynis** audits the system and produces a report with a hardening score and concrete suggestions.
It is a fast way to know where you stand without checking everything by hand.

```bash
apt install lynis       # or dnf install lynis
lynis audit system
# ... Hardening index : 72 [############        ]
# Suggestions: ... (list of things to improve, with references)
```

The **hardening index** gives you a number to track over time. The goal is not "100" (unrealistic and
sometimes counterproductive), but a curve that goes up and a report with no surprises.

## Applying repeatably: Ansible

Automation turns hardening from "something done by hand" into **code** that can be applied identically
to N machines and re-applied to fix drift. Ready-made Ansible roles already exist: some follow the CIS
Benchmarks item by item, while others, like the **DevSec** collection in the example below, use their
own baseline covering largely the same ground.

```yaml
# example: the DevSec baseline  (first: ansible-galaxy collection install devsec.hardening)
- hosts: servers
  become: true
  roles:
    - devsec.hardening.os_hardening     # permissions, sysctl, accounts...
    - devsec.hardening.ssh_hardening    # hardened sshd_config
```

```bash
ansible-playbook -i inventory hardening.yml --check   # --check: shows what would change (dry-run)
ansible-playbook -i inventory hardening.yml           # applies it
```

The benefit is twofold: you apply the *same* configuration across the whole fleet, and re-running the
playbook brings any drifted machine back to the desired state. It is the principle of [configuration as
code]({{< relref "post/iac-sicuro-policy-as-code" >}}) applied to operating system hardening.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I apply a ready-made CIS role with Ansible, isn't that a way to harden a system without understanding anything, and therefore the opposite of this entire series, which kept insisting on the "why"?</summary>
<p>That is the real risk of any automation: applying rules as a black box. The right way to use it is
the exact opposite. Automation <em>presupposes</em> understanding, it does not replace it, and this is
where the whole series pays off. A CIS role applied without understanding what it does produces two
predictable disasters. First, <em>it breaks things and you do not know why</em>: many Level 2 CIS
controls disable features, tighten permissions, and change SSH settings. If you do not understand what
you are applying, a service stops working and you are stuck, tempted to turn everything off. Second,
<em>you apply controls that do not fit your context</em>: not every rule makes sense everywhere (a
workstation benchmark differs from one for an exposed server), and choosing the level and the
exceptions requires knowing what you actually need. The understanding built in the previous chapters
is what lets you use automation <em>well</em>: you read the role and recognize the controls (ah, that
is the rp_filter sysctl, that is PermitRootLogin no, that mounts /tmp with nosuid), you understand why
they are there, you decide which ones to enable and which ones to waive deliberately, and when
something breaks you know how to diagnose it instead of giving up. Automation solves the problem of
<em>scaling and preventing drift</em> (applying the same thing to 50 machines, restoring the desired
state), which is a different, complementary problem to <em>knowing what to apply</em>. Someone who
understands everything but does it all by hand does not scale; someone who automates without
understanding builds a house of cards that collapses at the first unexpected issue and cannot put it
back up. The goal of this series was to give you the first piece precisely because the second piece,
on its own, is fragile. Automate, but automate what you understand.</p>
</details>
{{< /rawhtml >}}

## Conclusion

CIS Benchmarks give you the shared list, Lynis measures where you stand, and Ansible applies it
repeatably across the fleet while correcting drift. That is how hardening becomes systematic rather
than artisanal. This wraps up **Linux Hardening in practice**: from the [kernel permission
model]({{< relref "post/modello-sicurezza-linux" >}}) all the way to automation, with a constant
thread (least privilege, minimal surface, visibility) and a guiding principle: every control has a
*why*, and understanding it is what separates a hardened system from a ticked-off checklist. To start
over from the beginning, head back to the [series roadmap]({{< relref "post/linux-hardening-la-serie" >}}).
