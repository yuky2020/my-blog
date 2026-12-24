---
title: "SCA: the code you didn't write"
description: "80% of a modern application is third-party dependencies. Software Composition Analysis finds known vulnerabilities in those libraries, maps transitive dependencies and separates the CVE that affects you from the one you can ignore."
slug: "sca-e-dipendenze"
date: 2026-04-21T09:00:00+02:00
lastmod: 2026-04-21T09:00:00+02:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - SCA
    - Supply Chain
keywords:
    - SCA
    - software composition analysis
    - CVE
    - transitive dependencies
    - Dependabot
image: "cover-en.jpg"
toc: true
links:
  - title: "OWASP Dependency-Check"
    description: "Open source tool for finding CVEs in dependencies."
    website: https://owasp.org/www-project-dependency-check/
  - title: "GitHub Advisory Database"
    description: "Vulnerability database for open source dependencies."
    website: https://github.com/advisories
---

## Why it matters

[SAST]({{< relref "post/sast-analisi-statica" >}}) analyses the code we write. But in a modern application that
code is a fraction of the total: the rest is **dependencies**, open source libraries, transitively hundreds of
packages we've never read. **SCA (Software Composition Analysis)** deals with this code: it finds the *known*
vulnerabilities (CVEs) in the libraries we import. Log4Shell taught us how much a single line in a `pom.xml`
can weigh.

## The tree of transitive dependencies

The key point: you don't import the libraries you declare, you import their whole tree.

```mermaid
flowchart TD
    APP[Your app] --> A[web-library]
    APP --> B[http-client]
    A --> C[json-parser v1.2]
    B --> C
    B --> D[logging-lib v2.0<br/>CVE-2024-XXXX]
    style D fill:#fde2e4,stroke:#e63946
```

You declared `client-http`, but you end up with a vulnerable `logging-lib v2.0` *without ever having written
it* in your manifest. SCA resolves the whole tree and compares every node against the vulnerability databases.
Most of the CVEs that hit you live in **transitive** dependencies, the ones you didn't consciously choose.

## Not every CVE affects you

The SCA trap is the flood of alerts. A CVE in a library *doesn't mean* your app is vulnerable. Two questions
filter the noise:

```text {hl_lines=[2,3]}
For each reported CVE:
  1. Do I actually use the vulnerable function?   (reachability)
  2. Is the path exposed to hostile input?        (exploitability in my context)
If both are NO → low risk, planned patch, not an emergency.
```

The more advanced tools do **reachability analysis**: they check whether your code really calls the vulnerable
function. A CVE in a method you never invoke is low-priority noise; one in an authentication path exposed to
the internet is an emergency. Prioritising by context, not by number of alerts, is what keeps the team sane.
We'll see it in more depth in the chapter on
[vulnerability management]({{< relref "post/vulnerability-management-triage" >}}).

## Updating without breaking

SCA is useless if you don't then update. The practices that work:

- **Update bots** (Dependabot, Renovate) that open automatic pull requests for new versions, tested by CI.
- Committed **lockfiles**: the build is reproducible, you know exactly which version runs.
- **Small, frequent updates** instead of a jump of three majors every two years, which nobody dares to do
  because it would break everything.

## In the workflow

SCA lives in CI (on every pull request, analysing the manifest and the lockfile) and as a periodic scan of the
code already in production: a new CVE can surface on a dependency you haven't touched in months. This requires
knowing *what* actually runs in production: the artefact inventory, which is the subject of the SBOM, a few
chapters from now.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I keep updating dependencies at every CVE, don't I introduce instability and supply chain risk (a compromised new version) worse than the CVE itself?</summary>
<p>It's a real tension and it has to be managed, not ignored in either direction. Updating blindly at every
alert is as wrong as never updating: a new version can introduce regressions or (rare but serious) be a
compromised release, as in supply chain attacks where a maintainer's account gets broken into. The answer isn't
choosing between "always" and "never", it's <em>prioritising and verifying</em>. Prioritise: not every CVE is
an emergency, reachability analysis and context tell you which to patch now and which can wait for a planned
window, so you're not in perpetual upgrade. Verify: the update goes through CI with your tests, not straight to
production; you upgrade to versions that are a few days old, not at hour zero; you use the lockfile with hashes
so you know you're downloading exactly the expected artefact; and, for real supply chain risks, you lean on
provenance and signature verification (SLSA, Sigstore, the next chapters) instead of trusting the version
number alone. The risk of a known vulnerable dependency, with a public exploit, is almost always higher and
more certain than the hypothetical risk of a compromised release that provenance checks intercept. Disciplined
updating reduces both; not updating removes only one and leaves you the other, which is also the most
exploited.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

SCA sheds light on the code you didn't write: it resolves the transitive tree, finds known CVEs and, if done
well, prioritises them by reachability instead of by count. Together with SAST it covers code, ours and other
people's, statically. But both look at code *at rest*. Some defects only show when the application is running
and answering real requests: it's the turn of dynamic analysis, next chapter.
