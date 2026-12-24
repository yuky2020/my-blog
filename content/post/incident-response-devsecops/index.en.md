---
title: "Incident response in the DevSecOps world"
description: "The alert has fired: now what? In immutable, automated environments the response takes a different shape: you isolate and replace instead of repairing, use provenance to work out what is compromised, automate containment. The phases of IR and how the blameless postmortem closes the loop."
slug: "incident-response-devsecops"
date: 2026-09-08T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - Incident Response
    - Operations
keywords:
    - incident response
    - containment
    - immutable infrastructure
    - postmortem
    - SOAR
image: "cover-en.jpg"
toc: true
links:
  - title: "NIST SP 800-61 — Incident Handling"
    description: "The NIST guide to handling security incidents."
    website: https://csrc.nist.gov/pubs/sp/800/61/r3/final
  - title: "SANS Incident Handler's Handbook"
    description: "The operational phases of incident response."
    website: https://www.sans.org/
---

## Why it matters

[Detection]({{< relref "post/logging-detection-pipeline" >}}) fires. Now what? An alert without
a prepared response is real-time panic: improvised decisions, evidence destroyed by mistake,
long timelines. **Incident response (IR)** is the plan that turns chaos into procedure. And in a
DevSecOps world (immutable infrastructure, everything automated, verifiable artifacts) the response
takes a different shape from traditional IR: you exploit exactly the properties we built in the
previous chapters.

## The phases, briefly

```mermaid
flowchart LR
    PREP[Preparation<br/>runbooks, roles,<br/>access] --> DET[Detection<br/>+ analysis]
    DET --> CONT[Containment<br/>isolate]
    CONT --> ERAD[Eradication<br/>replace]
    ERAD --> REC[Recovery]
    REC --> LESS[Lessons learned<br/>postmortem]
    LESS -.improves.-> PREP
    style CONT fill:#fde2e4,stroke:#e63946
```

The NIST model is a cycle: you *prepare* first, then *detect and analyse*, *contain*, *eradicate*,
*recover*, and learn the *lessons* that improve preparation. The DevSecOps difference lies
in how containment and eradication are carried out.

## Isolate and replace, don't repair

In classic IR you "cleaned" a compromised server. In **immutable** infrastructure that is a mistake:
you don't know what the attacker touched, so you cannot trust any cleanup. The cloud-native model is
different:

```text {hl_lines=[2,3]}
Containment:   isolate the compromised pod/node (network policy; cordon only stops NEW pods)
               → preserve it for forensics, do NOT shut it down right away
Eradication:   replace it with a NEW instance from a CLEAN, signed artifact
               → don't repair the compromised one, replace it
```

Containment relies on [microsegmentation]({{< relref "post/microsegmentazione-nello-zero-trust" >}}):
a network policy that cuts the pod off from the rest of the cluster stops it without destroying the evidence.
On top of that, remove from the pod the label that ties it to its Deployment: the system immediately creates a healthy one, and the compromised one
stays there to be analysed.
Eradication relies on [signed]({{< relref "post/firma-artefatti-sigstore" >}}), immutable
artifacts: you redeploy a clean, verifiable version, certain of what it contains.

## Provenance as a forensic compass

During analysis, the properties built earlier become investigation tools. The
[SBOM]({{< relref "post/sbom-trasparenza" >}}) says exactly what was running in the compromised image.
SLSA **provenance** says which commit and which build it came from. Tamper-proof
[audit logs]({{< relref "post/logging-detection-pipeline" >}}) give you the
timeline. The question "what was touched?", which without this data takes weeks, becomes a
series of queries.

## Automation: containing at machine speed

Automated attacks move faster than a human. For high-confidence cases, containment can be
**automatic** (SOAR): the "pod exfiltrating data" detection triggers the isolation of the pod by itself,
then notifies the humans. Automation buys the minutes that count, with the same
caution as enforcement in runtime security: only on reliable signals, so you don't isolate healthy services
on a false positive.

## The blameless postmortem

The most neglected and most valuable phase. After the incident, a **blameless postmortem** reconstructs
what happened and *why the controls didn't stop it*, not who got it wrong. The output is not a
telling-off but concrete actions: a new detection rule, a tighter gate, a missing
control added to the pipeline. This is how the incident feeds improvement instead of repeating itself,
closing the DevSecOps loop.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> isn't the "blameless postmortem" just a way of holding nobody accountable? If nobody pays for the mistake, what stops it from happening again?</summary>
<p>It is the classic objection, and it rests on a wrong intuition about what prevents mistakes from
recurring. The idea that fear of blame improves safety is intuitive but disproven by decades of
practice in high-risk industries, from aviation to medicine: blame does not prevent mistakes,
it <em>hides</em> them. If you know that admitting a mistake costs you, your rational reaction does not become
"I'll be more careful", it becomes "I won't report it, I'll leave no traces, I'll say I don't know how it happened".
The result is that you lose exactly the information you need to fix the system, and the mistake
repeats, only now nobody tells you until it blows up again, bigger. "Blameless" does not
mean "no responsibility": it means separating the responsibility <em>for understanding and improving the
system</em> (collective, open, honest) from the hunt for a scapegoat (which destroys honesty
without adding any security). The blameless postmortem starts from a precise assumption: competent
people almost always make sensible choices with the information and tools they had at that
moment. So if someone made a mistake, the productive question is not "why is that person
incompetent?" but "why did the system <em>allow</em> that easy-to-make mistake to reach
production? where was the control that should have caught it?". This leads to concrete actions
that really do prevent a repeat (a missing gate, an absent detection, an ambiguous procedure,
a dangerous default value), while "let's fire whoever did it" leaves the system identical and ready
to trip up the next person in the same way. Real accountability, in this model, is following
through on the postmortem actions: that is what must be tracked and demanded. Punishing the individual is emotionally
satisfying and technically useless; fixing the system is the opposite, and it is the only thing that lowers the
incident rate over time.</p>
</details>
{{< /rawhtml >}}

## Conclusion

DevSecOps incident response isolates and replaces instead of repairing, uses SBOM, provenance and audit logs
as a forensic compass, automates containment on reliable signals and ends with a blameless
postmortem that improves the controls. The plan turns panic into procedure. Much of what we
have built (controls, audits, procedures) also has to be *demonstrated* to an auditor or a
regulator. Doing that without stopping delivery is compliance as code, the next chapter.
