---
title: "Culture and security champions: what holds it all together"
description: "Every tool in this series fails if people do not want security. Culture is what turns controls from obstacles into habits: security champions inside teams, security as an enabler rather than a brake, and blamelessness as the norm. The chapter that holds up all the others, and the close of the series."
slug: "cultura-security-champions"
date: 2026-09-29T09:00:00+02:00
lastmod: 2026-09-29T09:00:00+02:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - Culture
    - Team
keywords:
    - security champions
    - cultura della sicurezza
    - shift left
    - blameless
    - enablement
image: "cover-en.jpg"
toc: true
links:
  - title: "OWASP Security Champions Guide"
    description: "How to build and sustain a security champions program."
    website: https://owasp.org/www-project-security-culture/
  - title: "Google - Building Secure and Reliable Systems"
    description: "Culture and practices for secure, reliable systems at scale."
    website: https://sre.google/books/building-secure-reliable-systems/
---

## Why it matters

We have gone through twenty-eight chapters of tools, controls, and metrics. Yet all of it,
[SAST]({{< relref "post/sast-analisi-statica" >}}), [signing]({{< relref "post/firma-artefatti-sigstore" >}}),
[gates]({{< relref "post/security-gates" >}}), [metrics]({{< relref "post/metriche-devsecops" >}}),
rests on an assumption no tool can supply: that people actually *want* security. A team that treats
controls as the enemy will work around them, no matter how good they are. Culture is the invisible
infrastructure holding everything else up, which is why this is the last chapter and not the first:
by now it is clear *what* culture needs to support.

## The principle: security as an enabler

```mermaid
flowchart LR
    A[Security as<br/>brake / gatekeeper] --> A1[Team works around it<br/>→ friction, secrets, gaps]
    B[Security as<br/>enabler / guardrail] --> B1[Team adopts it<br/>→ fast AND secure delivery]
    style A1 fill:#fde2e4,stroke:#e63946
    style B1 fill:#e8f0fe,stroke:#4361ee
```

Framing is everything. A control experienced as a *brake* creates friction, and friction creates
workarounds: the disabled gate, the secret committed "just to move fast", the exception that becomes
the rule. A control experienced as a *guardrail*, something that lets you go fast *because* it keeps
you on the road, gets adopted. The job of culture is to shift perception from the first to the second:
security that provides tools, safe defaults, and useful feedback, rather than just saying "no".

## Security champions

The security team cannot be everywhere, and it should not be; that would just rebuild the silo
DevSecOps is meant to eliminate. The model that scales is the **security champion**: someone *inside*
each development team, not necessarily an expert, who acts as a bridge.

- **Brings security context into the team**: joins design decisions and raises the
  [threat modeling]({{< relref "post/threat-modeling-nel-ciclo" >}}) question at the right moment.
- **Brings team context back to security**: explains why a given gate is unworkable and where controls
  are creating pointless friction.
- **Spreads knowledge**: serves as the first point of contact, multiplying capability without
  multiplying the security team.

Champions only work if they are *supported* with dedicated time, training, and recognition, not when
it is just another title piled onto someone who is already overloaded.

## Safe defaults: culture in code

The most effective culture is one that does not demand daily heroism. Make the *safe path* the *easy
path*: pipeline templates that already ship with the checks,
[approved minimal base images]({{< relref "post/container-image-security" >}}), internal libraries
that are secure by default, and project scaffolds that start out
[hardened]({{< relref "post/kubernetes-hardening" >}}). That way developers do the secure thing
without having to think about it, and doing the insecure thing takes deliberate effort. That is
culture crystallized into tooling.

## Blamelessness as the norm

We saw this with [incidents]({{< relref "post/incident-response-devsecops" >}}) and with
[metrics]({{< relref "post/metriche-devsecops" >}}): blame hides problems, openness fixes them. A
culture where reporting a mistake or a security doubt is safe, even rewarded, is a culture that
*sees* its risks. One where admitting an error has a personal cost is a culture blind by choice. This
is not a soft detail: it is what decides whether your detection and incident response have anything
to work with, or whether everything gets swept under the rug until the big incident hits.

## Closing the series

Twenty-nine chapters, one thread: bring security *into* the development lifecycle instead of bolting
it on at the end. From the [why]({{< relref "post/cos-e-devsecops" >}}) of shift-left, to build
checks, to the [supply chain]({{< relref "post/supply-chain-slsa" >}}), the pipeline, Kubernetes
runtime, and operating over time. The tools we named will change; in two years some of them will have
different names. The principles will not: finding issues early costs less, trust only what you verify,
defend in depth, measure without fooling yourself, and above all make security a property of *how we
work*, not a department at the end of the chain. You cannot buy that property: you build it, one
culture shift and one safe default at a time.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> "changing the culture" sounds like the vague recommendation that closes every security article. Concretely, where does a team start if it currently sees security as a brake?</summary>
<p>You are right to be skeptical: "change the culture" as an abstract mandate is useless, because
culture is not decreed. It is built through concrete, repeated actions that change people's daily
experience. Here is where to start, in order of impact. First and strongest: remove friction before
adding controls. If security feels like a brake today, it is almost always because <em>it is one</em>:
noisy gates, false positives, manual processes. Before asking people to "appreciate security", make
existing controls less painful: tune false positives, put feedback in the pull request instead of a
separate report, and provide safe defaults that take no extra work. A single control going from
obstacle to invisible shifts perception more than any lecture. Second: make the safe path the easy
path, concretely. Ship a pipeline template with checks already wired in, an approved base image, a
project scaffold that starts hardened. Do not ask developers to remember to be secure; make them
secure by default so that being insecure takes effort. Third: appoint and support a security champion
per team, with real allocated time (not "on top of your real job") and visible recognition. That
person translates in both directions and becomes your multiplier. Fourth: pick one demonstrable win
and tell the story. A critical CVE patched in hours instead of weeks thanks to the SBOM; an incident
contained quickly thanks to detection; a secure deployment that was also <em>faster</em>. People
change habits when they see the benefit, not when someone asserts it. Fifth: make blamelessness real.
The next time someone reports their own mistake, the public response must be gratitude and a system
fix, not blame; a single wrong reaction here erases years of words. Notice what all five have in
common: none of them is "launch a culture campaign". They are concrete technical and management
actions (less friction, safe defaults, supported people, visible proof, safety in speaking up) whose
<em>sum</em>, over time, is what we call culture. Culture is not the starting point that practices
flow from; it is the outcome that emerges from repeated practices that make security, day after day,
the easy and worthwhile choice. Start with the actions, and culture follows.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Culture is what holds everything else up: security as an enabler rather than a brake, security
champions who multiply expertise inside teams, safe defaults that make the right path the easy one,
and blamelessness as the norm that keeps risks visible. The tools in this series only work inside
that frame, and you build that frame with concrete actions, not slogans. With that, the DevSecOps
series wraps up: the best security is not the kind bolted on at the end, it is the kind nobody
notices anymore because it is simply *how work gets done*.
