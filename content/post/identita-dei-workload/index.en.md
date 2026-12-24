---
title: "Workload identity"
description: "Applications and servers need access to cloud resources, but handing them static keys in a configuration file is the number one cause of stolen credentials. The answer is workload identity: roles assigned to the machine, automatic temporary credentials and federation, so that no long-lived secret ever has to exist."
slug: "identita-dei-workload"
date: 2026-07-14T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Cloud
tags:
    - Cloud
    - Workload Identity
    - IAM
keywords:
    - workload identity
    - instance role
    - credenziali temporanee
    - federazione OIDC
image: "cover-en.jpg"
toc: true
links:
  - title: "AWS — IAM roles for EC2"
    description: "How to assign roles to instances without static keys."
    website: https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_use_switch-role-ec2.html
  - title: "GCP — Workload Identity Federation"
    description: "Federating external identities without service account keys."
    website: https://cloud.google.com/iam/docs/workload-identity-federation
---

## Why it matters

An application in the cloud often has to read a database, write to storage, call another API. For that it
needs an identity. The wrong way, and unfortunately a very common one, is to create an IAM user, generate a
**static key** (access key / service account key) and paste it into a configuration file or an environment
variable. That key never expires and ends up in logs, Git repositories, backups and container images: it's
the number one cause of stolen cloud credentials. **Workload identities** exist so you never have to create
one.

## The mechanism: the machine IS the identity

```mermaid
flowchart LR
    APP[Application<br/>on a VM / container] -->|"asks for credentials"| MD[Local platform<br/>metadata service]
    MD -->|"temporary credentials<br/>that expire"| APP
    APP -->|"uses the credentials"| API[Cloud API]
    ROLE[Role assigned<br/>to the machine] -.defines permissions.-> MD
    style ROLE fill:#fde2e4,stroke:#e63946
```

Instead of giving a key to the application, you assign a **role to the machine** that hosts it (an
instance, a container, a function). The platform exposes a local *metadata service* from which the
application gets, on demand, **temporary** credentials that expire after minutes or hours and are renewed
automatically. No long-lived secret ever exists. Careful though: shutting down the machine doesn't revoke
credentials already issued, which stay valid until they expire.

## The names at the three providers

```text {hl_lines=[1,2,3]}
AWS   → IAM Role on EC2/ECS/Lambda (via Instance Metadata Service, use IMDSv2!)
GCP   → service account attached to the resource + metadata server
Azure → Managed Identity (system- or user-assigned)
```

The concept is identical: an identity tied to the resource, ephemeral credentials served locally. On AWS
it's important to enforce **IMDSv2** (the version of the metadata service that requires a token), because
v1 has been exploited in SSRF attacks to steal credentials from instances.

## Beyond the cloud: federation

And what if the workload runs *outside* the cloud, in a CI/CD pipeline on GitHub or an on-premise cluster?
That's where **federation (workload identity federation)** comes in: the external system presents a signed
OIDC token attesting its identity ("I am pipeline X of repo Y"), and the cloud exchanges it for temporary
credentials, without any static key ever changing hands. It's the modern way to let CI, external
Kubernetes and other clouds talk to your environment securely.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> a static key in a file is dead simple and works everywhere. Roles, metadata service, OIDC federation: aren't I adding fragile parts to solve a problem that good secrets management would already cover?</summary>
<p>No, and the distinction matters: secrets management (which we'll see in the next chapter) reduces the
risk of a key, while workload identity <em>removes it at the root</em>. They're complementary, not
alternatives. A static key, however well guarded in a vault, has three properties no management can take
away: it <em>exists</em>, so it can be read; it <em>doesn't expire</em>, so if it leaks it stays valid until
someone notices and revokes it manually; and it <em>has to travel</em> from the vault to the application,
multiplying the points where it can leak (logs, memory dumps, inspectable environment variables, container
images). Workload identity makes the static key <em>nonexistent</em>: the application never holds a
long-lived secret, it gets credentials that expire in minutes or hours and renew themselves. If an attacker
steals them they have a limited window, not permanent access; and if you can't wait for expiry, you can
revoke the role's active sessions. As for the "fragile parts": you don't build the metadata service or
OIDC federation, the platform provides them, already hardened. Your only job is to use the secure variant
(IMDSv2) and configure the federation conditions properly. In return you eliminate the whole category of
"static key found in the Git repo" incidents, which is among the most frequent of all. A key in a file is
simple the way leaving the door open is simple: the complexity you avoid today you pay for as a breach
tomorrow.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Workload identities eliminate static keys: the machine receives a role, gets temporary credentials from a
local metadata service, and outside the cloud OIDC federation exchanges signed tokens for ephemeral
credentials. No long-lived secret to guard. But some secrets (database passwords, third-party keys,
certificates) will always be unavoidable: how to store them is the topic of [secrets management and
KMS]({{< relref "post/gestione-segreti-e-kms" >}}), the next chapter.
