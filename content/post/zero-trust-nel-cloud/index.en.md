---
title: "Zero Trust in the cloud"
description: "In the cloud there's no perimeter to defend: only identities, APIs and configurations. Zero Trust becomes rigorous management of identities (human and workload), minimal permissions and resource posture. IAM, roles, CSPM and cloud risks."
slug: "zero-trust-nel-cloud"
date: 2026-09-08T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Cloud
    - Network Security
keywords:
    - Zero Trust cloud
    - IAM cloud
    - CSPM
    - least privilege cloud
    - workload identity
image: "cover-en.jpg"
toc: true
links:
  - title: "CSA — Cloud Security Guidance"
    description: "The Cloud Security Alliance guidelines on security in the cloud."
    website: https://cloudsecurityalliance.org/research/guidance
---

## Why it matters

The cloud is the context where Zero Trust isn't an architectural choice but the native condition:
there's no physical perimeter to defend, there's no "inside". There are **identities, APIs and
configurations**. A cloud resource is reached and controlled through API calls authenticated with
credentials; whoever has the right credential performs the action, from anywhere. This makes the
series' principles (strong identity, least privilege, continuous verification) literally the cloud's
security model, not an add-on.

## The perimeter is IAM

In the cloud, the control plane is the **provider's IAM**. Every action (reading a bucket, starting
a machine, deleting a database) is an API call authorised by an IAM policy. The most important
"firewall" isn't a network one: it's who can do what.

```mermaid
flowchart LR
    P[Principal:<br/>user or workload] -->|API call| API[Cloud API]
    API --> IAM{IAM policy}
    IAM -->|allow/deny| RES[Cloud resource]
    SIG[Identity + role + conditions] --> IAM
    style IAM fill:#fde2e4,stroke:#e63946
```

It's the [PDP/PEP]({{< relref "post/pdp-pep-il-motore-delle-policy" >}}) pattern: the provider's IAM is
both the decision engine and the enforcement, for every API. Governing IAM well *is* doing Zero Trust
in the cloud.

## Workload identity, not static keys

The most common and dangerous cloud mistake is the **static key**: long-lived credentials pasted into
code or an environment variable, which end up in a public repository and get abused. Zero Trust in the
cloud eliminates them in favour of native **workload identities**:

```text {hl_lines=[2,3]}
# anti-pattern vs Zero Trust
static key:     ACCESS_KEY + SECRET in code    → steal once, use forever
role/identity:  the workload assumes a role    → temporary, self-renewing credentials
```

A machine or a container **assumes a role** and receives **temporary** credentials that renew
themselves: the cloud-native version of the workload identity seen with
[SPIFFE/SPIRE]({{< relref "post/spiffe-e-spire" >}}). No secret to protect, automatic rotation,
short-lived theft.

## Least privilege, for real

IAM policies tend to bloat: `*:*` "to make things work", permissions added and never removed: cloud-flavoured
[privilege creep]({{< relref "post/least-privilege-e-jit" >}}). Zero Trust demands **minimal**
policies, based on actual use (the provider's tools show the permissions actually used vs granted), and
**conditions** on policies: only from certain networks, only with MFA, only on certain resources.

## CSPM: resource posture

Just as devices have a [posture]({{< relref "post/device-trust-e-posture" >}}), cloud resources have a
**configuration** that may or may not be secure: a public bucket, an unencrypted database, a security
group open to the world. **CSPM (Cloud Security Posture Management)** continuously analyses
configurations against best practices and flags drift. It's continuous verification applied to the
posture of the infrastructure, not of endpoints.

## Multi-cloud: federated identity

With several providers, identity fragmentation is the risk. Zero Trust pushes towards **federated
identity**: a central [IdP]({{< relref "post/identita-il-nuovo-perimetro" >}}) from which workloads and
users get access to the various clouds via federation (OIDC), instead of per-provider credential silos.
A single place to apply policy and revoke.

## Lab

With a cloud provider's free tier environment (or LocalStack for AWS locally):

1. Create a role with minimal permissions for a specific task (e.g. reading a single bucket).
2. Have a workload assume the role and verify that it receives **temporary** credentials, not a
   static key.
3. Try an action outside the role's permissions: it must be denied. (With LocalStack, first check that your
   edition actually enforces IAM policies: the free one usually accepts everything.)
4. Run an open source CSPM tool (e.g. Prowler, ScoutSuite) and read the findings on the
   configurations.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if everything in the cloud goes through the provider's IAM, aren't I just delegating my security to the provider and hoping they do it well?</summary>
<p>The <em>shared responsibility</em> model helps here, as it splits the duties clearly. The provider is
responsible for the security <em>of</em> the cloud (the physical infrastructure, the hypervisor, the
availability of the IAM service), and for that, yes, you trust them (and choose them carefully, like an
IdP). But security <em>in</em> the cloud (which IAM policies you write, whether you use static keys or
temporary roles, whether a bucket is public, whether you enable MFA) is entirely yours, and the provider
won't do it for you. The vast majority of cloud breaches don't come from a provider failure but from a
<em>customer misconfiguration</em>: a policy that's too broad, a leaked key, an exposed service.
Delegating to the provider's IAM doesn't mean delegating the <em>decisions</em>, it means having an engine
to apply them on, and those decisions, that is least privilege and posture, remain your job. CSPM exists
precisely to check that you're doing it well.</p>
</details>
{{< /rawhtml >}}

## Conclusion

In the cloud, Zero Trust is the native model: no perimeter, only identities, APIs and configurations.
It means governing IAM as the control plane, replacing static keys with temporary workload identities,
enforcing least privilege with conditions, and watching resource posture with CSPM. Responsibility for
configuration stays with you. One last frontier remains to cover: the data itself, the subject of Zero
Trust in the next chapter.
