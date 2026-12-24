---
title: "The shared responsibility model"
description: "In the cloud, security is split between provider and customer, but the dividing line moves depending on the service: IaaS, PaaS or SaaS change who protects what. Understanding where the provider's responsibility ends and yours begins is the first step, because almost every cloud breach starts on the customer's side."
slug: "modello-responsabilita-condivisa"
date: 2026-06-23T09:00:00+02:00
lastmod: 2026-06-23T09:00:00+02:00
categories:
    - Cloud
tags:
    - Cloud
    - Shared Responsibility
    - IaaS PaaS SaaS
keywords:
    - modello responsabilità condivisa
    - shared responsibility model
    - IaaS PaaS SaaS
    - sicurezza cloud
image: "cover-en.jpg"
toc: true
links:
  - title: "AWS — Shared Responsibility Model"
    description: "AWS's official split of responsibilities."
    website: https://aws.amazon.com/compliance/shared-responsibility-model/
  - title: "Microsoft — Shared responsibility in the cloud"
    description: "How Azure divides responsibilities between provider and customer."
    website: https://learn.microsoft.com/azure/security/fundamentals/shared-responsibility
---

## Why it matters

The most dangerous sentence in the cloud is "the provider takes care of it anyway". It is half true, and
it is exactly the wrong half to make you feel safe. The **shared responsibility model** establishes that
security is a two-person job: the provider protects the security *of* the cloud (data centres, hardware,
hypervisor, physical network), you protect security *in* the cloud (your data, identities,
configurations). Almost every cloud incident you read about in the news falls on **your** side of the line.

## Where the line goes

The crucial point: the line isn't fixed, it moves with the type of service.

```mermaid
flowchart TD
    subgraph IaaS["IaaS (e.g. VM)"]
        I1[Provider: hardware, network, hypervisor]
        I2[You: OS, patches, apps, data, identity, config]
    end
    subgraph PaaS["PaaS (e.g. managed database)"]
        P1[Provider: also OS and runtime]
        P2[You: data, access, app config]
    end
    subgraph SaaS["SaaS (e.g. office suite)"]
        S1[Provider: almost the whole stack]
        S2[You: data, users, sharing permissions]
    end
    style I2 fill:#fde2e4,stroke:#e63946
    style P2 fill:#fde2e4,stroke:#e63946
    style S2 fill:#fde2e4,stroke:#e63946
```

The further you move towards SaaS, the less you manage, but **data and identities are always yours**, in
every model. There is no cloud service where "who can access your data" is the provider's
responsibility.

## The three constants that are always yours

Whatever the service, there are three things nobody ever delegates to the provider:

```text {hl_lines=[1,2,3]}
1. DATA        → classification, encryption, who accesses it
2. IDENTITY    → accounts, roles, permissions, MFA
3. CONFIG      → security settings of the services you use
```

This is where breaches happen: a storage bucket made public, an account without MFA, a role with
administrative permissions left to an application. The provider did its job; the configuration was yours.

## The default settings trap

Providers ship defaults that favour *ease of getting started*, not maximum security. A new bucket is often
private by default today (it became so after years of incidents), but a thousand other options (logging
off, encryption not enforced, broad network rules) remain your job. "Secure by default" is not
guaranteed: it has to be checked service by service.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if the hard part (data centres, hypervisor) is done by the provider with huge teams anyway, isn't my part the trivial one? Why should I study it so much?</summary>
<p>Because it is exactly the other way round: the provider's part is hard but <em>solved and automated</em>
by thousands of engineers and certifications, while your part looks trivial but <em>falls entirely on
you, changes with every service, and doesn't forgive</em>. The provider protects the hypervisor once, for
all customers, with mature processes; you instead have to configure every bucket, every role, every
network rule correctly, every time, across dozens of different services, each with its own settings and
defaults. A single bucket made public by mistake, a single role with excessive permissions assigned to a
compromised application, a single admin account without MFA: none of these needs a genius attacker, and
all three are on your side of the line. Cloud breach statistics have confirmed it for years: the vast
majority don't exploit a flaw in the provider but a <em>customer misconfiguration</em>. The provider's part
is hard and they do it precisely because it can be standardised; your part looks easy precisely because
every single decision is simple, and it is that simplicity repeated thousands of times, on services you
don't know well, that produces the hole. Studying it isn't pedantry: it is focusing attention where
incidents really happen.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The shared responsibility model says who protects what, and the answer changes between IaaS, PaaS and
SaaS, except for data, identity and configuration, which are always yours. That is where almost all
incidents land. Once it is clear what is on you, the first control to master is the real perimeter of the
cloud: identity. It is the next chapter, [IAM: identity and
access]({{< relref "post/iam-identita-e-accessi" >}}).
