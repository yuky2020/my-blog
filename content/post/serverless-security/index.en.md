---
title: "Serverless security"
description: "With serverless functions you don't manage servers or patches, and this removes whole classes of risk, but moves others. The attack surface becomes the code, the dependencies, each function's permissions and the triggers that invoke it. Why in serverless least privilege per function and distrust of input matter more than ever."
slug: "serverless-security"
date: 2026-10-06T09:00:00+02:00
lastmod: 2026-10-06T09:00:00+02:00
categories:
    - Cloud
tags:
    - Cloud
    - Serverless
    - Lambda
keywords:
    - serverless security
    - lambda security
    - function permissions
    - event injection
image: "cover-en.jpg"
toc: true
links:
  - title: "OWASP — Serverless Top 10"
    description: "The main security risks specific to serverless."
    website: https://owasp.org/www-project-serverless-top-10/
  - title: "AWS Lambda — Security"
    description: "Security model and best practices for Lambda functions."
    website: https://docs.aws.amazon.com/lambda/latest/dg/lambda-security.html
---

## Why it matters

Serverless (AWS Lambda, Azure Functions, Cloud Functions) takes abstraction to the extreme: you don't
manage servers, you don't patch the operating system, you don't size capacity. This really **removes**
some classes of risk: no OS to keep up to date, no exposed servers to harden. But
security doesn't vanish: it **moves**. The attack surface concentrates on what remains yours:
the code, its dependencies, each function's permissions, and the data coming in from triggers.

## Where the risk moves

```mermaid
flowchart LR
    TRIG["Trigger<br/>(HTTP, queue, storage, DB...)"] -->|"event = untrusted<br/>input"| FN[Function]
    FN -->|"own permissions<br/>(IAM role)"| RES[Cloud resources]
    DEP[Code<br/>dependencies] -.part of the function.-> FN
    style TRIG fill:#fde2e4,stroke:#e63946
```

Three hot spots:

- **The event is untrusted input.** A function is invoked by *triggers*: an HTTP request, a
  queue message, an uploaded file, a database record. Every event is external input to
  validate: injection doesn't disappear with serverless, it just uses a different front door.
- **Every function has its own permissions.** With lots of small functions, it's easy to give them all a
  broad role "for convenience". That's the opposite of what's needed: [least
  privilege]({{< relref "post/principio-minimo-privilegio" >}}) must be applied **per function**, so that
  a compromised function can only touch its own resources.
- **Dependencies are your code.** A function is your code plus the libraries it imports: a
  vulnerable dependency is a vulnerability in the function. They must be scanned like any other
  software.

## Least privilege, multiplied

```text {hl_lines=[2,3]}
Common serverless antipattern:
  a single "FunctionRole" with broad permissions, shared by 50 functions
  → compromise ONE function and the attacker has the permissions of ALL
Correct pattern:
  one role per function, with ONLY that function's permissions
  → the blast radius stays confined to that single function
```

Serverless multiplies the number of identities (one per function): it's an opportunity for fine-grained
least privilege, or a trap if you give in to the convenience of a single role. Granularity here isn't a
luxury: it's what stops a marginal function from becoming the key to everything.

## Ephemeral doesn't mean invulnerable

A serverless myth: "functions last a few seconds, so there's no persistence to attack". It's
true that the environment is ephemeral, but the attacker doesn't need to persist *in the function*: it's enough
to use its **permissions** during those seconds of execution to read data, call other resources, exfiltrate. And
environments are often *reused* between invocations, leaving secrets or data from the previous
request in memory. Ephemerality reduces persistence, not impact.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> serverless takes away the OS, patches and servers to manage, which is most of what this series talks about. Isn't it inherently much safer, to the point that worrying so much about it is counterproductive?</summary>
<p>It's safer on some axes and the same or more insidious on others, and treating it as "secure by
construction" is precisely the mistake that leads to real serverless incidents. What you really gain,
and it's a lot: no operating system to patch (a huge source of vulnerabilities disappears), no
exposed servers to harden, no capacity to protect against exhaustion, and isolation of execution
environments handled by the provider. This removes whole classes of attack, and it's a real advantage.
But what remains is the very heart of this series, not its periphery: <em>identity and permissions</em>
(every function is a principal with a role, and least privilege per function is more critical than ever,
because there are many functions), <em>input validation</em> (every trigger is a front door for
untrusted data, and injection lives very well in serverless), <em>dependencies</em> (your code plus the
libraries, scannable like any software), <em>secrets</em> and <em>data</em> (handled as everywhere).
On top of that, serverless introduces risks of its <em>own</em>: the proliferation of functions with permissions
nobody reviews, triggers that link services into hard-to-follow chains, reuse of environments.
The feeling of "safer, so I worry about it less" is exactly what leads to giving all the
functions the same broad role and skipping input validation "it's only a tiny function anyway".
Serverless moves security work from infrastructure to code and permissions: it's less work in
total, but concentrated where a mistake costs dearly. Use that to do what remains well, not to
stop looking at it.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Serverless removes OS and servers, but moves the risk to code, dependencies, validation of trigger
input and permissions, with least privilege *per function* as the central defence. So far we've
looked at individual services; above them all is the way you organise accounts, which sets the banks
of the whole environment. That's the next chapter, [multi-account and landing
zones]({{< relref "post/multi-account-landing-zone" >}}).
