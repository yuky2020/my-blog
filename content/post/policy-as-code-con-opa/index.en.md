---
title: "Policy as code with OPA"
description: "Access policies written in prose or scattered across apps cannot be verified or versioned. Open Policy Agent turns them into code: a single engine, a language (Rego), testable decisions. How it becomes the Zero Trust PDP."
slug: "policy-as-code-con-opa"
date: 2026-08-18T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Network Security
keywords:
    - OPA
    - Open Policy Agent
    - Rego
    - policy as code
    - authorization
image: "cover-en.jpg"
toc: true
links:
  - title: "Open Policy Agent"
    description: "The CNCF general-purpose policy engine."
    website: https://www.openpolicyagent.org/
  - title: "Rego — Policy Language"
    description: "The declarative language used to write policies for OPA."
    website: https://www.openpolicyagent.org/docs/latest/policy-language/
---

## Why it matters

So far we have described policies in words: "group X accesses resource Y", "only from
compliant devices". But where do these rules *live*? Too often scattered through the code of every
application, each with its own logic, impossible to verify or change all at once. Zero
Trust needs a single [PDP]({{< relref "post/pdp-pep-il-motore-delle-policy" >}}), and
**policy as code** is how you build it: rules become versioned, tested code,
applied by a single engine. **Open Policy Agent (OPA)** is the reference tool.

## The problem with scattered policies

```mermaid
flowchart TD
    subgraph Prima["Scattered policies (anti-pattern)"]
        A1[App A<br/>if user.role == admin] 
        A2[App B<br/>different logic]
        A3[App C<br/>forgotten]
    end
    subgraph Dopo["Policy as code (OPA)"]
        PEP1[App A] --> OPA{{OPA}}
        PEP2[App B] --> OPA
        PEP3[App C] --> OPA
        OPA --> POL[(Rego policies<br/>versioned + tested)]
    end
    style A3 fill:#fde2e4,stroke:#e63946
    style OPA fill:#fde2e4,stroke:#e63946
```

With scattered policies, nobody knows what the system's effective rule is, updating it means
touching N applications, and the forgotten one (App C) is the hole. With OPA, the authorisation
logic is **extracted** from the apps: each one asks OPA "may I?", and OPA answers based on
central policies.

## OPA: decisions as data

OPA is a general-purpose engine. The application (the PEP) sends it a JSON **input** (who, what,
context) and OPA evaluates the policies, returning a **decision**. The app no longer holds the logic,
only the question.

```rego
# policy.rego — allow only group 'ordini-rw' to write, from a compliant device
package authz

import rego.v1   # no longer needed from OPA 1.0 onwards

default allow := false

allow if {
    input.action == "write"
    "ordini-rw" in input.user.groups
    input.device.compliant == true
}
```

```json
// input the PEP sends to OPA
{ "action": "write",
  "user":   { "groups": ["ordini-rw"] },
  "device": { "compliant": true } }
// → decision: allow = true
```

The policy is **declarative** (Rego): it describes *what* is allowed, not *how* to compute it. It is readable,
single, and above all **testable**.

## The decisive advantage: testability

Because policies are code, you can **test them like code**. You write cases ("the admin must
be able to write", "a user with no group must be denied", "non-compliant device always denied") and
run them on every change, in CI. A security rule becomes verifiable before reaching
production, instead of discovering its effects in the field.

```text {hl_lines=[2,3]}
# in the CI pipeline
opa test policy/            # runs the policy tests
opa eval --fail-defined ... # validate before deploy
```

## Where it plugs into Zero Trust

OPA is the reusable PDP in every context seen in the series:

| Context | PEP querying OPA |
|---|---|
| App / API | reverse proxy or application middleware |
| Kubernetes | admission controller (Gatekeeper) |
| [Service mesh]({{< relref "post/service-mesh-e-zero-trust" >}}) | Envoy sidecar (ext_authz) |
| Infrastructure | Terraform validation, CI/CD |

One policy language, one engine, applied everywhere: it is the concrete realisation of
"write the policy in one place, apply it in a thousand" from chapter 05.

## Lab

With OPA in the lab:

1. Write a Rego authorisation policy (as above) and its tests; run `opa test`.
2. Start OPA as a server and query it with different JSON inputs, watching the decisions.
3. Put a reverse proxy in front of a test app and configure it to call OPA on every
   request (the proxy is the PEP, OPA the PDP).
4. Change the policy in OPA only and check that the effect applies without touching the app.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> doesn't centralising all authorisation in OPA recreate the bottleneck and single point of failure of the PDP?</summary>
<p>It is the same tension as in <a href="/p/pdp-pep-il-motore-delle-policy/">chapter 05</a>, and OPA is
designed around the answer. Unlike a monolithic remote PDP, OPA runs
<em>distributed and local</em>: it runs as a sidecar or library next to every service and evaluates policies
in memory in microseconds, with no network call for each decision. Policies and data are
<em>distributed</em> to the OPA instances (bundles downloaded periodically from a central point), so
control is centralised but execution is not: if the central distributor is unreachable, the OPA
instances keep deciding with the last bundle. You get the best of both worlds: centralised governance and
testing, local and resilient evaluation. The single point of failure would only remain in
an architecture that queries a single remote OPA server on every request, which is exactly the pattern
to avoid.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Policy as code with OPA turns access rules from scattered, invisible logic into single, versioned,
testable code, evaluated by a distributed engine that acts as PDP in every context:
apps, Kubernetes, mesh, infrastructure. It is how you make the Zero Trust PDP real. We have
built identity, segmentation and policy; but Zero Trust does not decide just once. The next
chapter closes the loop: continuous verification and risk-adaptive access.
