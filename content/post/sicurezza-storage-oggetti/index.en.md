---
title: "Object storage security"
description: "The accidentally public bucket is the most iconic and most frequent cloud data breach. Object storage (S3, Blob Storage, Cloud Storage) is simple to use and very easy to expose. How layered access control works, why blocking public access must be forced upstream, and the other protections that matter."
slug: "sicurezza-storage-oggetti"
date: 2026-08-04T09:00:00+02:00
lastmod: 2026-08-04T09:00:00+02:00
categories:
    - Cloud
tags:
    - Cloud
    - Storage
    - S3
keywords:
    - bucket pubblico
    - object storage security
    - S3 security
    - block public access
image: "cover-en.jpg"
toc: true
links:
  - title: "AWS — S3 Block Public Access"
    description: "The account and bucket level control for blocking public access."
    website: https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html
  - title: "Azure — Secure Blob Storage"
    description: "Security recommendations for Azure object storage."
    website: https://learn.microsoft.com/azure/storage/blobs/security-recommendations
---

## Why it matters

If there's one symbolic image of cloud incidents, it's the **accidentally public bucket**: millions of
customer records, database backups, internal documents, all reachable by anyone who knows (or
guesses) the URL. Object storage is the most used and simplest cloud service, and precisely its
simplicity makes it easy to expose. A single wrong flag, a badly copied policy, and private
data becomes public without any warning.

## Layered access control

```mermaid
flowchart TD
    REQ[Request for an object] --> BPA{Block public<br/>access on?}
    BPA -->|yes| DENY[Denied if access<br/>would be public]
    BPA -->|no| POL{Bucket policy<br/>+ ACL + IAM}
    POL -->|allows| OK[Access]
    POL -->|denies| DENY
    style BPA fill:#fde2e4,stroke:#e63946
```

Access to an object is decided by the combination of several levels: the requester's **IAM policies**,
the **bucket policies**, the old per-object **ACLs**, and, above everything, **block public
access**. The latter is an upstream switch that *prevents* any configuration from making
the bucket public, even if a policy or ACL tried to. It must be turned on **at account level**,
so no new bucket can slip through.

## The rules that avoid 95% of disasters

```text {hl_lines=[1,2]}
1. Block public access ON at account level (default for everything)
2. No ACLs: disable them, use only policies (clearer and verifiable)
3. Encryption at rest enforced (also via a policy that rejects unencrypted uploads)
4. Versioning + MFA delete on critical buckets (anti-ransomware, anti-mistake)
5. Access only via private endpoints where possible, not over the Internet
```

Point 1 alone eliminates almost all public bucket breaches. Point 4 protects against
accidental deletions and ransomware that encrypts or deletes data: with versioning, previous
versions remain recoverable.

## Temporary access instead of public permissions

A bucket is often made public "because a file needs to be shared". It doesn't: there are **signed
URLs (presigned URLs)**, temporary links that grant access to *one* object for *a limited time*,
without opening anything to the world. It's the right way to let an external user download a file without
exposing the bucket.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> providers now make buckets private by default and warn you if something is public. Isn't the public bucket problem solved by now, making all these precautions superfluous?</summary>
<p>It's much less frequent than it was, but "solved" is a dangerous illusion, because the defaults protect
only the most obvious scenario and leave uncovered all the others that cause today's breaches. Private
by default protects a <em>new bucket created without thinking about it</em>, but not against the real cases:
someone who <em>deliberately</em> makes a bucket public "to get something working" and then
forgets; a bucket policy written broadly that grants access to "all authenticated users of the
cloud" (which doesn't mean your users, it means <em>anyone</em> with an account on that cloud,
a classic misunderstanding); a badly configured cross-account access; sensitive data placed in a bucket
meant for public content; or block public access turned off at account level by someone who
wanted to publish a static site and lowered the guard for everyone. Besides, the provider's warnings
depend on someone reading and understanding them: in an organisation with hundreds of buckets,
the warning gets lost in the noise. The precautions that remain indispensable are exactly the ones the defaults
don't cover: the block at <em>account</em> level (so nobody can make a single bucket public even if they
wanted to, without an explicit and tracked action), disabling ACLs, policies
written tight and checked with analysis tools, and signed URLs instead of public
access when you need to share. The default is the floor, not the ceiling: you raise the ceiling.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Object storage is powerful and treacherous: blocking public access at account level,
dropping ACLs, enforced encryption, versioning and signed URLs eliminate almost all
disasters. So far we've protected identity and data; now the discussion moves to the network, which in the cloud
is designed from scratch. That's the next chapter, [the virtual network: VPC and
subnets]({{< relref "post/rete-virtuale-vpc" >}}).
