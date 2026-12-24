---
title: "Policy as code in the pipeline"
description: "Rules written in a wiki do not enforce themselves. Policy as code turns 'no unsigned images', 'no privileged containers', 'approved base images only' into versioned code that the pipeline evaluates and enforces. OPA, Rego and the PDP/PEP pattern applied to CI/CD."
slug: "policy-as-code-pipeline"
date: 2026-06-23T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - Policy as Code
    - OPA
keywords:
    - policy as code
    - OPA
    - Rego
    - Conftest
    - guardrail
image: "cover-en.jpg"
toc: true
links:
  - title: "Open Policy Agent"
    description: "The general-purpose, cloud-native policy engine."
    website: https://www.openpolicyagent.org/
  - title: "Conftest"
    description: "Tests configuration files with policies written in Rego."
    website: https://www.conftest.dev/
---

## Why it matters

[IaC scanning]({{< relref "post/iac-security" >}}) applies *predefined* rules. But every
organisation has rules of *its own*: "only images from approved registries", "every resource must have an
owner tag", "no security groups open to the world in production". Written in a wiki, these rules
do not enforce themselves: they get broken through carelessness or haste. **Policy as code** turns them
into versioned, testable code that is applied automatically. It is the general theme we already
discussed with [OPA]({{< relref "post/policy-as-code-con-opa" >}}); here we put it to work in the
pipeline.

## The PDP/PEP pattern, again

Policy as code is the same [PDP/PEP]({{< relref "post/pdp-pep-il-motore-delle-policy" >}}) pattern
as Zero Trust, applied to artefacts and configurations instead of network access:

```mermaid
flowchart LR
    CI[Pipeline step<br/>PEP] -->|"is this manifest/<br/>image compliant?"| OPA[OPA<br/>PDP]
    POL[(Rego policies<br/>versioned in git)] --> OPA
    OPA -->|allow / deny<br/>+ reason| CI
    CI -->|if denied| STOP[Build failed<br/>with a clear message]
    style OPA fill:#fde2e4,stroke:#e63946
```

The pipeline is the **PEP** (asks and enforces); OPA is the **PDP** (decides based on policies). The policies
live in git: reviewed with pull requests, tested, with a history of who changed them and why.

## Rego: the rule as code

OPA uses **Rego**, a declarative language. A policy denies as long as a condition is not met:

```rego {hl_lines=[4,5]}
package pipeline

# deny any unsigned image
deny contains msg if {
  not input.image.signed
  msg := sprintf("immagine %v non firmata", [input.image.ref])
}
```

(Guides written before OPA 1.0 use the old `deny[msg] { ... }` form, which now gives an error.)

The result is not a mute boolean but an **actionable message**: the developer reads *why* the
build failed and *how* to fix it. That is what separates a useful guardrail from a frustrating gate.

## What you express as policy

- **On artefacts**: only signed images ([Sigstore]({{< relref "post/firma-artefatti-sigstore" >}})),
  with an SBOM, no critical CVEs, built from approved bases.
- **On Kubernetes manifests**: no privileged containers, no `latest`, mandatory resource limits,
  no plaintext secrets.
- **On IaC**: the custom rules the generic scanner does not know (*your* tagging,
  naming and network conventions).

Tools like **Conftest** evaluate configuration files (YAML, JSON, HCL, Dockerfile) against
Rego policies directly in the pipeline, with one command.

## Testing policies

The decisive advantage of policy as code is that the policies themselves are *testable*. You write cases
("this manifest must pass", "this other one must be rejected") and run them in CI. A policy
without tests is as fragile as code without tests: it can become too permissive without anyone
noticing.

## One engine, many enforcement points

The same policy ("only signed images") can apply in the pipeline *and* at the cluster's door via
[admission control]({{< relref "post/admission-control" >}}). One language, one rule
repository, several enforcement points: that is the consistency that makes security governable at scale, instead of
disconnected rules repeated in ten places.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if policy as code can block builds, what stops an overly strict rule (or a bug in a policy) from halting every deploy in the company?</summary>
<p>It is a concrete risk (a policy is code with veto power over delivery), and you manage it with the
same practices that make any other critical code safe, plus a few specific ones. First: treat policies
as software, not as sacred configuration. They live in git, go through reviewed pull
requests, and have <em>their own tests</em>: cases that must pass and cases that must be rejected,
run in CI on every change to the policy itself. An overly strict rule shows up as a red
test before reaching production, exactly like a regression in a service. Second: roll policies
out gradually. A new rule starts in <em>warn</em> mode (it reports but does not block),
you observe how much and what it would catch on real deploys for a while, and only when false positives are
under control do you promote it to <em>enforce</em>. That avoids a surprise block of the whole company on
day one. Third: you need an explicit, tracked emergency path: an exception or
break-glass mechanism that allows, with approval and audit, overriding a policy when it is clearly the policy
that is wrong during an incident, instead of leaving the only choice between "everyone stuck" and "we turn
everything off". Fourth, the choice of default behaviour per stage: in pipelines it is often best to fail closed
on critical security rules (better a blocked build than an unsigned image in production),
but the decision should be made consciously rule by rule, not suffered. The bottom line: the power to
block is exactly what makes a policy useful (a rule that cannot stop anything is not a
control, it is a suggestion), so the answer is not to remove the power, it is to surround it with tests, gradual
rollout and escape hatches, as you do with anything that can break production.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Policy as code turns the organisation's rules into versioned, tested and enforced code:
the PDP/PEP pattern brought into the pipeline, with actionable messages and a single rule repository for
several enforcement points. We have locked down code, artefacts and pipeline. Now those artefacts have to
run, and the first one is almost always a container: image security, next chapter.
