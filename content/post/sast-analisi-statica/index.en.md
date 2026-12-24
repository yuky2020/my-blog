---
title: "SAST: analysing code without running it"
description: "Static analysis reads source code looking for vulnerable patterns (SQL injection, path traversal, weak crypto) before it is even compiled. How it works, why it produces false positives and how to put it in the pull request without burying the team in noise."
slug: "sast-analisi-statica"
date: 2026-04-14T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - SAST
    - Code Analysis
keywords:
    - SAST
    - static analysis
    - taint analysis
    - Semgrep
    - CodeQL
image: "cover-en.jpg"
toc: true
links:
  - title: "Semgrep"
    description: "Fast, multi-language, rule-based static analysis."
    website: https://semgrep.dev/
  - title: "OWASP Source Code Analysis Tools"
    description: "Overview of static analysis tools."
    website: https://owasp.org/www-community/Source_Code_Analysis_Tools
---

## Why it matters

With [secrets out of the code]({{< relref "post/gestione-dei-segreti" >}}), we can analyse the code itself.
**SAST (Static Application Security Testing)** reads the source, without running it, looking for patterns that
lead to vulnerabilities. It's the first control that touches the logic of what we write, and it kicks in even
before compilation, at the furthest left point possible after threat modeling.

## What it finds (and what it doesn't)

SAST excels at *local defects recognisable in the code*:

- **Injection** (SQL, commands, LDAP): unsanitised input ending up in a query or a shell.
- **Path traversal**, **XSS**, insecure deserialisation.
- **Weak crypto**: MD5 for passwords, deprecated algorithms, hardcoded keys.
- **Dangerous patterns**: `eval`, string formatting in queries.

It doesn't see defects that only show up at runtime or come from *configuration*: a public bucket, a missing
header, wrong authorisation logic that the code expresses "correctly". For those you need DAST and
configuration analysis, later chapters.

## How it works: taint analysis

The heart of modern SAST is *tainted data flow* analysis: it follows a piece of data from an untrusted
**source** (user input) to a dangerous **sink** (a query), checking whether it goes through a *sanitizer*.

```mermaid
flowchart LR
    SRC["Source<br/>request.getParameter()"] -->|tainted data| F[Flow through the code]
    F --> SAN{"Goes through a<br/>sanitizer?"}
    SAN -->|no| SINK["Sink<br/>db.execute(sql)"]
    SAN -->|yes| OK[Safe]
    SINK --> V[VULNERABILITY:<br/>SQL injection]
    style V fill:#fde2e4,stroke:#e63946
```

If data gets from source to sink without sanitisation, the tool reports it. This explains both the power (it
finds non-obvious chains) and the limits (it doesn't know that a certain function *is* a sanitizer unless you
told it → false positive).

## The false positive problem

Naive SAST is famous for noise. A tool that reports 500 problems of which 480 are irrelevant gets turned off
within a week. The countermeasures in a healthy pipeline:

```yaml {hl_lines=[4,5,6]}
# illustrative schema: option names change from tool to tool
sast:
  fail_on: high          # block only on high severity, not on everything
  diff_aware: true       # analyse only the code changed in the PR
  baseline: true         # ignore existing debt, block the NEW
  suppress_with: comment # false positives are marked, tracked and reviewed
```

The highlighted lines are what make SAST bearable: **block only new high risk**, not all the historical debt,
and leave an explicit (tracked) way out for false positives.

## In the workflow

The right place is the **pull request**: feedback arrives as an inline comment, in context, to whoever just
wrote that code. Many teams also add SAST to the IDE (real-time feedback) and a step in CI as a gate. Custom
rules (Semgrep makes this easy) encode the *abuse cases* from the threat model: the threat becomes a rule that
fails if the flaw comes back.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if SAST has so many false positives and doesn't see runtime defects, why not rely only on DAST, which tests the real app?</summary>
<p>Because they see different things at different times, and dropping one leaves a hole. SAST has total
visibility on the code (every branch, every path, even those a dynamic test would never reach without the
right input) and gives feedback on the single line, while you're writing it, when fixing costs a minute. DAST
sees the live application, so it finds configuration and environment defects that SAST ignores, but only on
the paths it actually manages to exercise, and it arrives late, in staging, when the code is already written
and the mental context is lost. They aren't redundant, they're complementary: SAST is the broad, early
coverage paid for with noise, DAST is the realistic but late and partial confirmation. The answer to false
positives isn't to remove SAST, it's to configure it well (diff-aware, baseline, gate only on high severity,
rules tuned to your code) so the signal emerges from the noise. An injection defect found by SAST on the pull
request costs a comment; the same defect found by DAST in staging costs a ticket; found in production it costs
an incident. You want both nets, not the more comfortable one.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

SAST reads code without running it and follows tainted data from source to sink: broad, early, but noisy if
not tuned with diff, baseline and severity. It only catches the code *we* write, though. Most of a modern
application is code we didn't write: the dependencies. Analysing them is a different problem: Software
Composition Analysis, next chapter.
