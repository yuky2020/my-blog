---
title: "DevSecOps metrics: measuring without fooling yourself"
description: "Without metrics security is opinion; with the wrong metrics it is worse. Vulnerability MTTR, escape rate, control coverage, and why 'number of vulnerabilities found' is a toxic metric. How to measure speed and security together, and Goodhart's law."
slug: "metriche-devsecops"
date: 2026-09-22T09:00:00+02:00
lastmod: 2026-09-22T09:00:00+02:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - Metrics
    - Management
keywords:
    - metriche sicurezza
    - MTTR
    - DORA
    - escape rate
    - legge di Goodhart
math: true
image: "cover-en.jpg"
toc: true
links:
  - title: "DORA — DevOps Research"
    description: "The four key metrics that link performance and stability."
    website: https://dora.dev/
  - title: "OWASP DSOMM"
    description: "The DevSecOps Maturity Model for measuring how mature your controls are."
    website: https://dsomm.owasp.org/
---

## Why it matters

We have built controls along the whole cycle. Do they work? Are they improving? Without **metrics**,
security is opinion: whoever shouts loudest gets the resources. But the wrong metrics are worse than
none, because they push behaviour in the wrong direction with the apparent authority of a number.
This chapter is about what to measure to govern DevSecOps, and about the traps that turn a good
intention into a perverse incentive.

## The metrics that count

```mermaid
flowchart TD
    V[Speed<br/>DORA: deploy frequency,<br/>lead time] 
    S[Security<br/>vuln MTTR, escape rate,<br/>control coverage]
    V -->|not in conflict| EQ[A good programme<br/>improves BOTH]
    S --> EQ
    style EQ fill:#e8f0fe,stroke:#4361ee
```

- **Vulnerability MTTR** (Mean Time To Remediate): how long it takes from the discovery of a CVE to its
  fix in production. It is the queen of metrics: it measures the ability to *react*, which is what
  really matters.
- **Escape rate**: how many defects slip past the controls and reach production (or worse, an
  incident). It measures the *real* effectiveness of the control pipeline.
- **Control coverage**: what percentage of services has SAST, SCA, image scanning, signing. Security is
  as strong as the least covered link.
- **DORA metrics** (deploy frequency, lead time, change failure rate, time to restore): because security
  must not destroy speed, and the two have to be read *together*.

## MTTR: the shape that counts

An average MTTR hides the dangerous tail. The mean can be good while a few critical CVEs stay open for
months:

$$ \text{MTTR} = \frac{1}{n}\sum_{i=1}^{n} (t_{\text{fix},i} - t_{\text{scoperta},i}) $$

Averaging over all $n$ CVEs flattens the serious cases into the trivial ones. It is better to measure
MTTR *by severity* and look at **percentiles** (the 95th percentile of criticals), not the mean:
incidents live in the tail, in the few forgotten critical CVEs, not in the average value.

## The toxic metric: "vulnerabilities found"

Counting vulnerabilities *found* as a performance measure is a classic mistake. The more you look, the
more you find: the number goes up when you *improve* detection, and goes down when you *stop looking*.
Rewarding "few vulnerabilities found" is an incentive to look less, the exact opposite of the goal.
Count what concerns *managed risk* (MTTR, escape rate, coverage), not raw activity.

## Goodhart's law

> "When a measure becomes a target, it ceases to be a good measure."

This is the risk of *every* metric, not just one. If MTTR becomes the target people are judged on, they
will learn to close tickets quickly, maybe marking them "resolved" without resolving anything, or
downgrading severity to make the numbers work. The countermeasures: use metrics to *learn and steer*,
not to punish; look at *more than one* together so that gaming one worsens another (closing tickets in a
hurry pushes up the escape rate); and check in the field that the number reflects reality. The same
principle as the [blameless postmortem]({{< relref "post/incident-response-devsecops" >}}): metrics are
there to improve the system, not to find culprits.

## Maturity, over time

Beyond operational numbers, a model like **OWASP DSOMM** measures the *maturity* of controls over
time, the same logic as the [Secure SDLC]({{< relref "post/secure-sdlc" >}}): not "do you do SAST?" but
"at what level, with what coverage, how effectively?". It serves to show a trajectory of improvement,
which is what a security programme has to demonstrate more than any absolute value.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if every metric is subject to Goodhart's law and can be gamed, isn't it better to stop measuring and trust the experts' judgement?</summary>
<p>No, and that is the wrong conclusion to draw from Goodhart, a trap symmetrical to the one it warns
about. "Don't measure, trust judgement" sounds prudent but means going straight back to the world that
metrics solve: security as opinion, where resources go to whoever is most persuasive or most alarmist,
where you don't know whether you are getting better or worse, where you can't show anyone, not even
yourself, that a control is worth its cost. Expert judgement is valuable but it doesn't scale, can't be
verified and isn't protected from bias: two honest experts can disagree about where the risk is, and
without data the discussion never closes. Goodhart doesn't say "don't measure", it says "don't turn a
single measure into <em>the</em> target to optimise at all costs". The difference is huge. The practical
countermeasures exist and are what a mature programme applies: first, measure a balanced <em>set</em> of
metrics that hold each other in check, so that cheating on one worsens another: shortening MTTR by closing
tickets with nothing done blows up the escape rate and the reopen rate, and the trick shows. Second,
separate <em>learning</em> metrics (which you use to understand where to improve, and must never tie to
individual appraisals, or you corrupt them) from the <em>alignment</em> metrics you report upwards. Third,
use metrics as the start of a conversation, not as a verdict: a number getting worse is a question
("why?"), not a sentence. Fourth, periodically validate that the number reflects reality with spot checks,
red teams, real incidents: if the escape rate says zero but the incidents disagree, the metric is lying and
needs fixing. Expert judgement comes back in exactly here: it serves to choose the right metrics, to
interpret them, to catch what escapes the numbers. It isn't metrics <em>against</em> judgement, it is
metrics <em>informing</em> judgement. Giving up measuring for fear of Goodhart is like giving up driving for
fear the speedometer can be fooled: the answer to an imperfect instrument is to use it sensibly and put
others next to it, not to drive with your eyes shut.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Measuring DevSecOps means looking at MTTR by severity and percentiles, escape rate, control coverage and
DORA metrics together, never "vulnerabilities found", and always with Goodhart in mind: metrics steer and
teach, they don't punish. But no metric and no tool works if people don't want security. The last chapter
is the one that holds up all the others: culture and security champions.
