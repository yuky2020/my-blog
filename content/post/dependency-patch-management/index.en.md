---
title: "Patches and dependencies: debt that compounds"
description: "Outdated dependencies are the single most exploited entry point. Patching by hand does not scale, and patching blindly breaks things. Bot automation, continuously rebuilt base images, and virtual patching to buy time: how to handle the endless stream of CVEs without burning out the team."
slug: "dependency-patch-management"
date: 2026-08-11T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - Patch Management
    - Dependencies
keywords:
    - patch management
    - Renovate
    - Dependabot
    - virtual patching
    - CVE
image: "cover-en.jpg"
toc: true
links:
  - title: "Renovate"
    description: "Cross-platform dependency update automation."
    website: https://docs.renovatebot.com/
  - title: "CISA KEV Catalog"
    description: "The catalog of actively exploited vulnerabilities to patch first."
    website: https://www.cisa.gov/known-exploited-vulnerabilities-catalog
---

## Why it matters

[SCA]({{< relref "post/sca-e-dipendenze" >}}) and [SBOMs]({{< relref "post/sbom-trasparenza" >}})
tell you *what* is vulnerable. Finding is not fixing, though, and this is where the real work of the
*operate* phase starts: an endless stream of CVEs on software already running in production. Outdated
dependencies are, year after year, among the most exploited entry vectors of all, not because attackers
are clever, but because teams put off updates. The problem is not technical; it is about *keeping the
flow sustainable*.

## Debt that compounds on its own

Static code is not safe code: vulnerabilities come *to* it, not from it.

```text {hl_lines=[4]}
Giorno del rilascio:   0 CVE noti nelle dipendenze
3 mesi dopo:           3 CVE scoperti (tu non hai toccato nulla)
12 mesi dopo:          decine di CVE, e il salto di versione è ormai enorme
→ "non aggiorniamo per non rompere" → il costo di aggiornare cresce ogni mese
```

The paradox is simple: the longer you wait, the riskier the upgrade gets (three major versions in one
shot), and the longer you keep waiting. The only way out is **small, frequent updates**, made painless
through automation.

## Automating the flow

```mermaid
flowchart LR
    SRC[(New version<br/>or CVE)] --> BOT[Bot: Renovate /<br/>Dependabot]
    BOT -->|opens PR| CI[CI: build + test<br/>+ SCA]
    CI -->|green| MERGE[Auto or fast<br/>merge]
    CI -->|red| HUMAN[Human review]
    style BOT fill:#fde2e4,stroke:#e63946
```

A bot opens update pull requests; CI tests them; low-risk ones (patch and minor updates with green
tests) can be auto-merged, while the rest go to human review. The team stops chasing CVEs by hand and
manages a stream of already-tested PRs instead. Patching stops being a painful periodic project and
becomes an invisible daily routine.

## Not everything is urgent: prioritizing

Patching *everything right now* is both impossible and pointless. You prioritize by real risk, not by
count:

- **Active exploitation**: a CVE in the **CISA KEV** catalog (vulnerabilities exploited in the wild)
  comes before a hundred theoretical ones. That is what attackers are actually using.
- **Exposure**: internet-facing services and sensitive data come before internal services.
- **Reachability**: a CVE in code you actually execute matters far more than one in a function you
  never call. This is the core of [vulnerability management]({{< relref "post/vulnerability-management-triage" >}}).

## Base images: a dedicated flow

Container images have their own lifecycle: even if your app never changes, the base image accumulates
CVEs in OS packages. The right practice is to **rebuild images periodically** from the updated base (a
scheduled pipeline that rebuilds and redeploys), not only when application code changes. A
[minimal]({{< relref "post/container-image-security" >}}) image cuts this churn dramatically, simply
because there are fewer packages to patch.

## Virtual patching: buying time

When you cannot patch right away (no fix available, maintenance window is far off, legacy system), a
**virtual patch** buys you time: a WAF or [runtime security]({{< relref "post/runtime-security-falco" >}})
rules block the *exploitation* of the CVE while the real fix is being planned. It is a mitigation, not
a cure: it lowers immediate risk, but it does not remove the vulnerability.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> isn't auto-merging updates dangerous? A bot merging dependencies on its own sounds like the textbook vector for a supply chain attack.</summary>
<p>That is a fair concern, and the answer is neither "never auto-merge" nor "auto-merge everything". It
is calibrating automation to risk and wrapping it in controls, because the alternative, manual patching,
has a much higher and quieter failure rate. Start with the risk you raised: a compromised release
(hijacked maintainer account, typosquatting package) merged automatically into production. Here is how
you mitigate it. First, auto-merge never goes straight to production: it merges into a branch that runs
through <em>your</em> full CI (build, tests, SCA, policy) and then your deployment pipeline with its own
gates. It is not "the bot pushes to prod", it is "the bot proposes, your checks decide". Second, you
only auto-merge the low-risk tier: patch and minor updates with clean changelogs and green tests, never
major bumps or security-critical dependencies, which stay under human review. Third, you enforce a
<em>time quarantine</em>: Renovate can wait until a release is N days old before proposing it
(<code>minimumReleaseAge</code>), so malicious releases, which are usually caught and pulled quickly,
do not hit you at hour zero. Fourth, hash-pinned lockfiles guarantee you download the exact artifact
you expect, and provenance verification (SLSA/Sigstore) adds a check on origin. Now look at the flip
side: not automating means updates pile up because "there is no time", debt compounds, and you end up
running for months with <em>known CVEs that have public exploits</em>, a far more certain and more
exploited risk than a compromised release slipping past quarantine. Manual patching fails silently by
omission, and it is one of the most common vectors in real breaches. Well-calibrated automation trades
that huge, certain risk for a small one you can manage with quarantine, tests, and provenance. The right
question is not "do I trust the bot?" but "do I trust my automated checks more than I trust someone to
patch by hand on time?" Almost every time, the honest answer is yes.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Outdated dependencies are the most exploited vector because debt compounds on its own: you handle it
with small, frequent updates automated by bots, continuously rebuilt base images, prioritization by real
exploitation (KEV), and virtual patching to buy time. Deciding *what* to patch first, though, requires a
way to compare thousands of CVEs: metrics, context, triage. That is vulnerability management, the next
chapter.
