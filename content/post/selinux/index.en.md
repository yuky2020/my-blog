---
title: "SELinux"
description: "SELinux adds mandatory access control to Linux: a system-wide policy that not even root can override, based on labels and rules about what each process may touch. It's scary because of its reputation as 'the thing that breaks everything and gets disabled', but understanding its modes, contexts and troubleshooting flow makes it a powerful ally. Enforcing, context and audit2allow."
slug: "selinux"
date: 2026-05-05T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - SELinux
    - MAC
keywords:
    - SELinux
    - mandatory access control
    - enforcing permissive
    - audit2allow
image: "cover-en.jpg"
toc: true
links:
  - title: "SELinux Project Wiki"
    description: "Reference documentation on SELinux concepts and tools."
    website: https://github.com/SELinuxProject/selinux/wiki
  - title: "RHEL — Using SELinux"
    description: "Practical guide to using SELinux on RHEL/Fedora."
    website: https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html/using_selinux/
---

## Why it matters

Everything we've seen so far is **discretionary access control**: the owner of a resource
decides, and root overrides every check. The limit is obvious: if a service running as root (or a
process that gets root) is compromised, DAC won't stop it. **Mandatory access control
(MAC)** adds a system-wide policy that applies *on top of* DAC and applies **to root too**:
even if a process is root, it can only do what the SELinux policy allows its *type*. It's
very powerful confinement, and the wrong answer, `setenforce 0`, is also the most common one.

## The idea: labels and types

In SELinux every process and every resource has a **label (context)**, and the policy defines which
interactions between labels are allowed. The field that matters most is the **type** (type enforcement).

```bash
ls -Z /var/www/html/index.html     # file context
# unconfined_u:object_r:httpd_sys_content_t:s0
#                       ^^^^^^^^^^^^^^^^^^^^ the TYPE: "web content for httpd"
ps -eZ | grep nginx                # process context
# system_u:system_r:httpd_t:s0 ...  ← the web process runs in type httpd_t
```

The policy says, in essence: "a `httpd_t` process may read `httpd_sys_content_t` files". If the
web server (confined in `httpd_t`) is compromised, it **cannot** read `/etc/shadow`
(`shadow_t`) or write anywhere: the policy forbids it, root or not.

This applies to **confined** processes. The administrator logging in from the console is usually `unconfined_t`, and can even turn
SELinux off: the boundary protects against compromised services, not against someone who already has full control.

## The three modes

```bash
getenforce                     # Enforcing | Permissive | Disabled
setenforce 1                   # Enforcing: applies the policy (THE GOAL)
setenforce 0                   # Permissive: does NOT apply it, but LOGS violations (for diagnosis)
```

```text {hl_lines=[2,3]}
Enforcing   → the policy is applied (production)
Permissive  → doesn't block but records what it would block → use it to DIAGNOSE, not to surrender
Disabled    → SELinux off (avoid: you also lose the labels)
```

The wrong reflex is to switch to `Disabled` at the first problem. The right one is to switch to `Permissive`
*temporarily* to see *what* would be blocked, understand it, fix the policy, and go back to
`Enforcing`.

## Troubleshooting that isn't scary

When "something doesn't work and I suspect SELinux", the flow is precise:

```bash
# 1. denials end up in the audit log
ausearch -m avc -ts recent            # shows recent Access Vector Cache denials
# 2. sealert explains in human language and suggests the fix
sealert -a /var/log/audit/audit.log
# 3. often a boolean or the right context is enough, don't disable everything
```

Two adjustments cover most cases:

```bash
# A) BOOLEANS: predefined switches for common behaviours
getsebool -a | grep httpd                     # e.g.: httpd_can_network_connect
setsebool -P httpd_can_network_connect on     # -P = persistent

# B) CONTEXTS: give the right label to files in non-standard paths
semanage fcontext -a -t httpd_sys_content_t "/srv/web(/.*)?"
restorecon -Rv /srv/web                        # reapplies the contexts
```

## When you need a new rule: audit2allow

If a legitimate application needs an access that no boolean covers, you generate a **policy
module** from the denials, without disabling anything.

```bash
ausearch -m avc -ts recent | audit2allow -M myapp_local
semodule -i myapp_local.pp        # installs the module: grants ONLY what was needed
```

Careful: `audit2allow` must be used with judgement. Grant only what is really legitimate, not everything
the app tries to do (it may also try things that should rightly be blocked).

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> SELinux has a reputation for breaking applications and being horribly complicated. Since I already have tight DAC, capabilities and systemd sandboxing, isn't it more pragmatic to disable it and live in peace?</summary>
<p>It's the most common line of reasoning, and also the one that throws away the strongest protection exactly when
you'd need it most. Start with the reputation: SELinux "breaks apps" almost always because files are in the wrong
place (bad context) or a boolean is missing, two things you diagnose in minutes with
<code>ausearch</code> and <code>sealert</code> and fix with one command, without disabling anything. The
real complexity (writing policy from scratch) doesn't concern you in 95% of cases: you use the distribution's targeted
policy and tweak it with booleans and contexts. Now the substance: tight DAC, capabilities
and systemd sandboxing are excellent, but they share a limit: they operate within the discretionary model and,
above all, depend on <em>you</em> having configured them correctly for every service.
SELinux adds something the others don't: <em>mandatory</em> confinement, defined at
system level, which also holds against a process that has become root and stays in place even
where you forgot to sandbox. The case that matters is this: a service has a vulnerability that
allows code execution and maybe escalation to root. At that point DAC no longer stops anything
(root overrides everything), and if you hadn't sandboxed that service with systemd, the attacker is free. With
SELinux enforcing, instead, the process stays confined in its type: the compromised web server, even
as root, can't read /etc/shadow or write outside its directories, because the policy doesn't
allow it for <code>httpd_t</code>. It's exactly the defence that steps in when all the others have
given way. Disabling it to "live in peace" means giving up the one layer that an attacker with
root can't simply bypass, in exchange for not having to learn two commands. The real pragmatism is
keeping it enforcing and learning the troubleshooting flow: it's far less work than its reputation
suggests, and it covers exactly the worst-case scenario.</p>
</details>
{{< /rawhtml >}}

## Conclusion

SELinux imposes a system policy that confines every process to its type and that not even root
can override; the secret is not to disable it but to use `Permissive` to diagnose, booleans and contexts
to fix, `audit2allow` for the remaining cases. There is a second approach to MAC, simpler to
read and based on paths instead of labels: [AppArmor]({{< relref "post/apparmor" >}}),
next chapter.
