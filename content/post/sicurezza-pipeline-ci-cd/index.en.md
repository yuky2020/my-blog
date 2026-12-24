---
title: "CI/CD pipeline security"
description: "The pipeline has access to the code, the production secrets and the right to deploy: it's the most valuable target and often the least defended. Ephemeral runners, least-privilege tokens, OIDC instead of static keys and defence against hostile workflows."
slug: "sicurezza-pipeline-ci-cd"
date: 2026-06-09T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - CI/CD
    - Pipeline
keywords:
    - CI/CD security
    - OIDC
    - runner effimeri
    - pipeline poisoning
    - least privilege
image: "cover-en.jpg"
toc: true
links:
  - title: "OWASP Top 10 CI/CD Security Risks"
    description: "The top ten risks of CI/CD pipelines."
    website: https://owasp.org/www-project-top-10-ci-cd-security-risks/
  - title: "SLSA — Build track"
    description: "Integrity requirements for build systems."
    website: https://slsa.dev/spec/
---

## Why it matters

[SLSA]({{< relref "post/supply-chain-slsa" >}}) and [Sigstore]({{< relref "post/firma-artefatti-sigstore" >}})
make the build verifiable, but they rest on an assumption: that the pipeline itself isn't already
compromised. And it's an ideal target. CI/CD reads the source code, holds the production
secrets, and has the right to **deploy**. Whoever controls the pipeline doesn't need to break into
production: they get there through the front door. Yet it's often the least hardened environment of
all.

## Why it's such a rich target

```mermaid
flowchart TD
    P[CI/CD pipeline] --> C[Access to ALL<br/>the source code]
    P --> S[Production secrets:<br/>cloud, registry, DB]
    P --> D[Right to DEPLOY<br/>to production]
    P --> X[Runs code<br/>from untrusted PRs]
    style P fill:#fde2e4,stroke:#e63946
```

A single environment concentrates access to the code, powerful secrets and deploy privileges. And on top of that it runs
code supplied by others: an external contribution, a build dependency, a script in a workflow.
This combination (high privileges *and* execution of untrusted code) is exactly what you
avoid in every other system.

## The controls that matter

### 1. Ephemeral runners

A persistent runner accumulates state from one build to the next: cached secrets, leftover files,
processes. A malicious job can leave a backdoor that hits the following jobs. **Ephemeral
runners** are born clean for every job and die right after: no state to poison. It's also a
requirement for the higher SLSA levels.

### 2. Least-privilege tokens

A job's token should be able to do *exactly* what that job needs and nothing more:

```yaml {hl_lines=[3,4]}
# GitHub Actions: explicit, minimal permissions per job
permissions:
  contents: read      # reads the code, doesn't write it
  id-token: write     # for OIDC (signing / deploy), no static secrets
# everything else: denied by default
```

The default of many pipelines is the opposite: an all-powerful token used by every job. On GitHub recent repositories start
read-only, older ones often don't: check. Restricting per job
limits the damage of a single compromised step.

### 3. OIDC instead of static keys

Putting long-term cloud keys in CI secrets is a permanent risk. With **OIDC** the
pipeline proves its identity to the cloud provider and receives *temporary* credentials for that job:
no static key to steal, the same principle as Sigstore's keyless signing.

### 4. Defence against workflows from untrusted PRs

Pull requests from forks are potential hostile code. Essential rules: don't give secrets to
workflows triggered by external PRs, require manual approval before running them, and **pin
actions to a hash** (`uses: actions/checkout@<sha>`), not to a mutable tag that an attacker could
move.

On GitHub the most dangerous spot has a name: **`pull_request_target`**. This event runs with the repository's secrets
even for PRs from forks. If the workflow downloads and runs the PR's code, anyone can steal them.

## Discipline with third-party actions

Every `uses:` in the pipeline is third-party code with the job's access. A tag like `@v3` can be
repointed by the author (or by whoever compromises them) to different code. Pinning to the commit hash makes
what runs immutable, and it should be treated like any dependency: inventoried, updated with
judgement, verified.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> pinning every action to a hash and giving every job minimal permissions sounds like a lot of friction; with dozens of repositories, doesn't it become unmanageable?</summary>
<p>The friction is real, but it's a one-off configuration cost, while the risk it removes is
permanent and materialises in the worst way; and the answer at scale isn't to give up on it, it's
to automate it. Take hash pinning: yes, a tag is more convenient than a sha, but a tag is
<em>mutable</em>, and recent history is full of actions and packages whose tag was repointed to malicious
code after thousands of pipelines were already using it, with full job access, secrets included.
Pinning turns "I run whatever is behind v3 today" into "I run exactly this commit
that I checked". At the scale of dozens of repos you don't do it by hand: you do it with the same tools you
already use for dependencies. Renovate or Dependabot update the hashes with tested pull requests, exactly
as they do with libraries, so you stay up to date without blindly trusting a tag. Same for
minimal permissions: you don't write them repo by repo, you impose them with an organisation policy (read-only
default permissions at org level, shared workflow templates, and a pipeline check, even with OPA,
that flags jobs with excessive permissions). The point is that the pipeline is the highest-privilege environment
you have: it concentrates code, secrets and the right to deploy. It's exactly the place where configuration
friction is justified, because a single compromised step here isn't a bug in one service, it's
access to all the services. The question to flip is: with dozens of repositories that can deploy to
production, can you afford for them <em>not</em> to be hardened?</p>
</details>
{{< /rawhtml >}}

## Conclusion

The pipeline concentrates code, secrets and the right to deploy, and it runs untrusted code: treat it
as the most critical environment, not the most neglected one. Ephemeral runners, least-privilege tokens, OIDC
instead of static keys and hash-pinned actions are the basic controls. One class of
protection deserves a chapter of its own, because much of infrastructure today is born from code:
Infrastructure as Code and its risks, next chapter.
