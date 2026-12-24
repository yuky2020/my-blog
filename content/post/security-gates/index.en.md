---
title: "Security gates: blocking without strangling"
description: "A gate that blocks on everything gets bypassed; one that never blocks is decorative. The useful security gate is the one that stops only new high risk, tells debt apart from regression and leaves a tracked way to make exceptions. How to design gates the team doesn't want to switch off."
slug: "security-gates"
date: 2026-08-18T09:00:00+02:00
lastmod: 2026-08-18T09:00:00+02:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - CI/CD
    - Quality Gates
keywords:
    - security gate
    - quality gate
    - baseline
    - break the build
    - fail closed
image: "cover-en.jpg"
toc: true
links:
  - title: "OWASP — CI/CD Security"
    description: "Practices for integrating security controls into the pipeline."
    website: https://owasp.org/www-project-devsecops-guideline/
  - title: "DORA — Accelerate metrics"
    description: "The metrics that tie delivery speed to stability."
    website: https://dora.dev/
---

## Why it matters

All the controls in the series ([SAST]({{< relref "post/sast-analisi-statica" >}}),
[SCA]({{< relref "post/sca-e-dipendenze" >}}), [image scanning]({{< relref "post/container-image-security" >}}),
[policy]({{< relref "post/policy-as-code-pipeline" >}})) at some point have to decide: *do I stop
this build or not?* That decision is the **security gate**. And it's where DevSecOps lives or dies
in practice: a badly designed gate doesn't make you secure, it makes you *slow*, and a slowed-down team finds a
way to switch it off. The goal is a gate the team *doesn't want* to bypass.

## The two symmetric failures

```mermaid
flowchart TD
    A[Gate too strict<br/>blocks on everything] --> A1[Frustrated team<br/>→ disables or ignores<br/>→ ZERO security]
    B[Gate too loose<br/>never blocks] --> B1[Decorative<br/>→ risk gets through<br/>→ ZERO security]
    style A1 fill:#fde2e4,stroke:#e63946
    style B1 fill:#fde2e4,stroke:#e63946
```

Both extremes lead to the same place: zero effective security. The useful gate lives in the
middle, and it stays there thanks to three principles.

## 1. Baseline: block the new, not the old

An existing repository has a *debt* of pre-existing problems. A gate that demands clearing it
before accepting any commit blocks all work: unacceptable. The **baseline** separates
debt from regression:

```text {hl_lines=[3]}
Existing problems (baseline)  →  tracked, planned, do NOT block
NEW problems introduced by the PR  →  BLOCK
# result: you never get worse, and you pay down debt when you can, without stopping everything
```

This way the gate guarantees that things don't get worse with each commit, while the debt shrinks in a
planned way, not in a big bang that paralyses.

## 2. Severity and context, not counting

Blocking on "any finding" produces noise and workarounds. You block on what matters: **high/critical**
severity, reachable, on exposed services. The threshold is tuned to the service's risk:
an internet-facing service handling sensitive data gets a stricter gate than an internal tool.
[Vulnerability management]({{< relref "post/vulnerability-management-triage" >}}) gives the criteria for
deciding what is really "high".

## 3. Tracked exceptions, not hidden bypasses

Sometimes you have to release *despite* a finding: a false positive, a knowingly accepted
risk, an emergency. If the only way is to disable the gate, sooner or later it stays disabled. A
mature gate offers an **explicit exception path**: the finding is marked as accepted, with an
owner, a justification and an expiry date, and stays *tracked*. The difference between a tracked
exception and a hidden bypass is everything: the first is a visible, reviewable risk
decision, the second is a hole nobody remembers.

## Fail closed or fail open?

What happens if the *control itself* fails (the scanner errors out, the policy service is
down)? For critical security controls, **fail closed** (block) is the prudent default: better
a stopped build than an unverified image in production. For informational controls,
**fail open** (pass with a warning) stops an infrastructure problem from blocking all delivery.
The choice should be made *deliberately* for each gate, not suffered as the accidental behaviour of the
tool.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> doesn't the tracked exception path inevitably become the shortcut everyone uses to push anything through, hollowing out the gate from inside?</summary>
<p>It can, but only if you design it as a rubber stamp instead of a decision, and the difference
lies in four concrete details. First, the exception must cost <em>enough</em> not to be the path
of least resistance: it requires approval from someone other than the requester (the four-eyes
principle), and a written justification that becomes a record, not a silent flag in a file. If
accepting a risk is more awkward than fixing it in the easy cases, the easy cases get fixed. Second,
the exception must <em>expire</em>: not "accepted forever" but "accepted until the 30th of next month",
after which the gate blocks again. This stops exception debt from piling up
silently: every exception is a time-boxed commitment, not an amnesty. Third, exceptions must be
<em>visible and measured</em>: a dashboard showing how many active exceptions there are, on which services,
who approved them, when they expire. Once exceptions become a number somebody
looks at (and a growing trend is an alarm signal discussed in the security metrics) they stop
being invisible and therefore abused. Fourth, you must distinguish the exception (a knowingly accepted
risk) from false positive suppression (the finding isn't real): the latter improves the
tuning of the tool and is healthy, the former is a risk decision that needs weighing. The bottom line:
the exception path isn't a weakness of the gate, it's what makes it <em>sustainable</em> and therefore
maintained. A gate with no way out gets disabled at the first legitimate emergency, and once
disabled it protects nothing. A gate with tracked, approved, expiring and measured exceptions stays
on, and the residual risk is <em>known and managed</em> instead of hidden. Would you rather have a hundred exceptions
you can count and expire, or a switched-off gate nobody talks about anymore?</p>
</details>
{{< /rawhtml >}}

## Conclusion

The useful security gate is a balance: it blocks new high risk thanks to the baseline, decides by
severity and context instead of by count, offers tracked exceptions instead of bypasses, and
chooses fail-closed or fail-open deliberately. A gate the team wants to keep on is worth more than a
perfect one that gets disabled. But "high risk" has so far been a label: how do you really measure and
compare one vulnerability against the others? That's vulnerability management, next chapter.
