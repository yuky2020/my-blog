---
title: "DAST: testing the live application"
description: "Some flaws only show up when the app is running: misconfigurations, missing headers, logic exposed to hostile input. DAST attacks the application from the outside the way an adversary would. Its strengths, its limits, and how to run it in a pipeline without waiting hours."
slug: "dast-analisi-dinamica"
date: 2026-04-28T09:00:00+02:00
lastmod: 2026-04-28T09:00:00+02:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - DAST
    - Testing
keywords:
    - DAST
    - analisi dinamica
    - OWASP ZAP
    - black box
    - scanning
image: "cover-en.jpg"
toc: true
links:
  - title: "OWASP ZAP"
    description: "The open-source security proxy for dynamic testing."
    website: https://www.zaproxy.org/
  - title: "OWASP Web Security Testing Guide"
    description: "The methodical guide to web application security testing."
    website: https://owasp.org/www-project-web-security-testing-guide/
---

## Why it matters

[SAST]({{< relref "post/sast-analisi-statica" >}}) and [SCA]({{< relref "post/sca-e-dipendenze" >}})
look at code standing still. A running application is more than the sum of its source files: it has a
configuration, a web server, HTTP headers, sessions, and an environment. **DAST (Dynamic Application
Security Testing)** tests it *live*, attacking it from the outside the way an adversary would,
without seeing the source code. It finds what only exists at runtime.

## Black box: the attacker's perspective

DAST knows nothing about the code: it sends requests, watches the responses, and infers.

```mermaid
flowchart LR
    Z[DAST scanner] -->|crawl: discovers<br/>URLs and forms| APP[Running app<br/>staging]
    Z -->|malicious payloads:<br/>', < script >, ../| APP
    APP -->|responses,<br/>status codes, errors| Z
    Z --> R[Report:<br/>XSS, injection,<br/>missing headers,<br/>misconfiguration]
    style R fill:#fde2e4,stroke:#e63946
```

First it *crawls* to discover URLs, parameters, and forms; then it *attacks* by injecting payloads
and watching whether the app reacts in a telling way. It finds:

- **Misconfigurations**: missing security headers, cookies without flags, overly verbose error
  pages, dangerous HTTP methods enabled.
- **Runtime-confirmed vulnerabilities**: an XSS that actually fires, an injection that returns data,
  an open redirect.
- **Session and authentication issues** observable from the outside.

## The upside: few false positives

Where SAST says "this *might* be exploitable", DAST often *proves* exploitation: it sent the payload
and saw the response. A confirmed DAST finding is almost always real, because it reproduces the
attack. That makes it valuable as a cross-check on SAST suspicions.

## The limits to keep in mind

```text {hl_lines=[2,3]}
Structural limits of DAST:
  - Partial coverage: only tests paths it can REACH
  - Slow: a full scan can take hours
  - No code location: says "there is an XSS here", not "line 42 of file X"
  - Needs a running environment, close to production
```

Coverage is the subtlest limit: if the scanner cannot navigate a complex flow (a multi-step wizard,
an area behind login), it will not test it. That is why you give DAST authentication credentials and,
ideally, a map of the endpoints (an OpenAPI definition), so it attacks the APIs too rather than only
the pages it can click through.

## In the workflow

Because it is slow, it sits in a different place than SAST:

- **Fast "baseline" scan** on every staging deploy: a few minutes, passive and quick checks only, as
  a lightweight gate.
- **Full scan** nightly or weekly, off the critical path of the pipeline.
- **Never in production without caution**: DAST sends real payloads; running it against production
  can create junk data or, worse, trigger real actions. Use a faithful staging environment.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if DAST finds confirmed vulnerabilities with few false positives, isn't it simply better than SAST? Why keep both?</summary>
<p>"Better" depends on what you measure, and on the two metrics that matter most, the two flip. DAST
wins on <em>precision</em> (its findings are often proven) and <em>realism</em> (it sees the app as
an attacker does, with its configuration and environment). It loses on <em>coverage</em> and
<em>timing</em>, which matter just as much as precision for a serious flaw. Coverage: DAST only tests
the paths it can reach by navigating; a code branch triggered only by a rare input will never be
exercised, whereas SAST still reads it. Timing: DAST requires a running app in staging, so it arrives
after code is already written and integrated, whereas SAST gives line-by-line feedback on the pull
request, when fixing a bug costs a review comment instead of a release cycle. And there is a class of
flaws DAST cannot pinpoint: it tells you "there is an XSS at this URL", not "it comes from this
function", so fixing it still means tracing back into the code. The right mental model is not a
contest, it is a pipeline of progressively finer and later nets: broad, early SAST and SCA on the
code, realistic, confirmatory DAST on the live app, then runtime controls in production. Dropping one
does not buy you more precision; it leaves a hole at a specific point on the timeline.</p>
</details>
{{< /rawhtml >}}

## Conclusion

DAST attacks the live application from the outside: it finds misconfigurations and runtime flaws that
static code hides, with few false positives, at the cost of partial coverage and long run times. SAST
and DAST together cover both code and behavior. There is a third, hybrid viewpoint, though:
instrumenting the app *from the inside* while it is being tested, combining code visibility with
runtime realism. That is IAST and RASP, in the next chapter.
