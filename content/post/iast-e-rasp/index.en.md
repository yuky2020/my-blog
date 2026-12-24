---
title: "IAST and RASP: security from the inside"
description: "Instrumenting an application from the inside combines SAST's code visibility with DAST's realism. IAST watches during testing, RASP defends in production. What they solve, the performance cost, and when they are worth it."
slug: "iast-e-rasp"
date: 2026-05-05T09:00:00+02:00
lastmod: 2026-05-05T09:00:00+02:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - IAST
    - RASP
keywords:
    - IAST
    - RASP
    - instrumentation
    - runtime protection
    - agent
image: "cover-en.jpg"
toc: true
links:
  - title: "OWASP - IAST"
    description: "Interactive Application Security Testing: concepts and tools."
    website: https://owasp.org/www-community/Vulnerability_Scanning_Tools
  - title: "OWASP - RASP"
    description: "Runtime Application Self-Protection: what it is and where it fits."
    website: https://owasp.org/www-community/
---

## Why it matters

[SAST]({{< relref "post/sast-analisi-statica" >}}) sees the code but not the runtime;
[DAST]({{< relref "post/dast-analisi-dinamica" >}}) sees the runtime but not the code. **IAST** and
**RASP** bridge the gap by instrumenting the application *from the inside*: an agent runs inside the
process and watches the real flow of data through the code while the app handles real requests. They
combine SAST's exact localisation with DAST's realism.

## IAST: watching during tests

**IAST (Interactive AST)** is an agent active *during tests* (functional, DAST, QA). As test traffic
passes through the app, the agent sees from the inside whether tainted input reaches a dangerous
sink, this time in the actual running code rather than by inference.

```mermaid
flowchart LR
    T[Tests / DAST<br/>generate traffic] --> APP
    subgraph APP[Instrumented app]
        AG[IAST agent<br/>watches from inside]
    end
    APP --> AG
    AG --> F["Precise finding:<br/>line + data path<br/>+ triggering request"]
    style F fill:#fde2e4,stroke:#e63946
```

The result is the best of both worlds: few false positives (it *saw* it happen) **and** exact
localisation (line of code, not just URL). The downside is that it only covers what the tests
exercise: if there is no test traffic on a path, IAST sees nothing there.

## RASP: defending in production

**RASP (Runtime Application Self-Protection)** takes the same principle into **production** with a
different role: not watching, but *blocking*. Living inside the app, the agent intercepts dangerous
operations at runtime and stops them when it sees an exploit in progress.

```text {hl_lines=[3]}
Richiesta → entra nell'app → RASP osserva l'operazione reale
  query SQL che contiene la struttura di un'injection?   → blocca
  tentativo di leggere /etc/passwd via path traversal?   → blocca
  → decide sul COMPORTAMENTO reale, non su firme di pattern come un WAF
```

The difference from a WAF: a WAF sits *outside* and guesses from the requests; RASP sits *inside*
and sees what the app is actually about to do with that input. Fewer false positives, at the cost of
living inside the process.

## The cost: performance and coupling

Nothing is free. An in-process agent adds overhead (CPU, latency) and couples itself to the specific
runtime (JVM, .NET, Node): it has to be maintained, updated, and tested on every language upgrade.
RASP in production also adds a stability risk: a buggy agent can degrade or crash the very app it is
supposed to protect. That is why these are not default controls, but targeted choices for high-value
applications where the benefit justifies the weight.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if RASP sees and blocks attacks from inside the app, doesn't it make WAF, SAST, and DAST redundant?</summary>
<p>No, and thinking that way leads to a single point of defence, which is the opposite of layered
security. RASP has a structural flaw that the other controls do not: <em>it only protects the app if
the attack actually reaches the app</em>, and it does so by burning the app's own resources. A WAF in
front absorbs the background noise (automated scans, trivial payloads, volumetric spikes) before they
ever touch the process, leaving RASP to deal only with what gets through; removing it means letting
every single attempt land inside the JVM. SAST and DAST act <em>before</em> release: their goal is to
make sure the vulnerability does not exist in production, not to defend it once it is there. Relying on
RASP alone is like saying "leave the bugs in the code, runtime will block them", except RASP can fail,
can be bypassed, or can be switched off over a performance issue, and in the meantime the flaw is
still sitting there. There is also the stability risk already mentioned: RASP lives in the process, so
a bug in it degrades the app. The right model is defence in depth: kill bugs to the left with SAST and
DAST, filter the bulk with the WAF, and keep RASP as the last internal net for exploits that get past
everything else, not as a replacement for any of them.</p>
</details>
{{< /rawhtml >}}

## Conclusion

IAST and RASP instrument the app from the inside: IAST combines precision and realism during testing,
while RASP blocks exploitation in production. They cost performance and coupling, so you pick them
for high-value services, not everywhere. So far we have tested what we can imagine going wrong; what
is still missing is a way to find the bugs we did *not* imagine, by hammering the app with unexpected
input. That is fuzzing, in the next chapter.
