---
title: "Exposure and perimeter"
description: "What you expose to the Internet is your attack surface. In the cloud it's easy to open endpoints without noticing: public IPs, load balancers, APIs, management ports. How to keep exposure to a minimum, put a WAF in front of what stays public, and use private endpoints to let services talk without going through the Internet."
slug: "esposizione-perimetro-cloud"
date: 2026-08-18T09:00:00+02:00
lastmod: 2026-08-18T09:00:00+02:00
categories:
    - Cloud
tags:
    - Cloud
    - Perimeter
    - WAF
keywords:
    - superficie d'attacco
    - endpoint privati
    - WAF cloud
    - private link
image: "cover-en.jpg"
toc: true
links:
  - title: "AWS — PrivateLink"
    description: "Private access to services without exposing them to the Internet."
    website: https://docs.aws.amazon.com/vpc/latest/privatelink/
  - title: "OWASP — Web Application Firewall"
    description: "What a WAF is and how to use it to protect web applications."
    website: https://owasp.org/www-community/Web_Application_Firewall
---

## Why it matters

With the [internal network]({{< relref "post/rete-virtuale-vpc" >}}) designed, the question that determines your
risk is: *what is reachable from the Internet?* Every public endpoint (an IP, a load balancer, an
API, an open port) is a point that anyone, from anywhere, can try to attack. In the cloud it is
surprisingly easy to expose something without meaning to: a public IP assigned by default, a
database opened "for a test", a reachable management console. Reducing the attack surface is
the most effective way to reduce risk: what is not exposed cannot be hit from outside.

## The hierarchy of reduction

```mermaid
flowchart TD
    Q[Does this service need to be<br/>reachable from outside?] -->|No| PRIV[No public IP:<br/>private network / private endpoints only]
    Q -->|"Yes, but only by us"| VPN[VPN or Zero Trust access:<br/>not open to the world]
    Q -->|"Yes, really public"| WAF[Behind load balancer + WAF,<br/>only the ports needed]
    style PRIV fill:#d8f3dc,stroke:#2d6a4f
    style WAF fill:#fde2e4,stroke:#e63946
```

The first question for every service is "does it really need to be on the Internet?". Most of the time the
answer is no: databases, queues, internal services, management panels have no reason to be
public. What stays public out of necessity (a website, an API) goes **behind a load balancer and a
WAF**, exposing only the strictly necessary ports.

## The WAF: filtering application traffic

For what is legitimately public, a **Web Application Firewall** inspects HTTP requests and
blocks malicious patterns (injection, cross-site scripting, automated scanners) before they reach
the application. Cloud WAFs (AWS WAF, the Azure/GCP equivalents) offer managed rules against known
threats (OWASP Top 10), rate limiting against abuse, and blocking by geography or IP reputation. It does not
replace secure code, but it stops the background noise and buys time to react.

## Private endpoints: talking without the Internet

Provider services (storage, managed databases, queues) are often reachable through public
endpoints even when you only use them internally, and the traffic goes out and comes back through the Internet for
no reason. **Private endpoints (PrivateLink, Private Endpoint, Private Service Connect)** create an
access point to the service *inside* your private network: the traffic never touches the Internet, you reduce the
surface and often the transfer costs too.

```text {hl_lines=[2,3]}
Management ports NEVER on the Internet:
  SSH (22), RDP (3389), DB console → via bastion, VPN or Zero Trust access
  never "0.0.0.0/0 port 22": it's the number one open invitation to brute force
```

## Conclusion

The attack surface is what you expose: the rule is to expose as little as possible, put a WAF in front
of what stays public, and use private endpoints to let services talk without going through the Internet.
And never, ever leave management ports open to the world.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> doesn't cutting exposure to zero and putting everything behind a VPN make daily work really awkward? Sometimes opening a port "on the fly" saves hours.</summary>
<p>The port opened "on the fly" is precisely the mechanism behind a huge share of
compromises, and the inconvenience you avoid is tiny compared with what you risk. But the real point is that
the choice is not between "secure and awkward" or "insecure and convenient": modern tools make secure
access convenient too. An SSH or RDP port open to <code>0.0.0.0/0</code> is found by automated
scanners within minutes, not days: the Internet is scanned constantly, and an exposed database or
management console gets brute force and exploit attempts almost immediately. The
saving of "a few hours" of configuration is paid for with an incident that costs weeks. And the
dichotomy is false: modern Zero Trust access (identity-aware proxies, managed bastions, ephemeral
access solutions) lets you reach a private machine with one command, authenticating with your own
identity and MFA, <em>without</em> opening any port to the Internet and <em>without</em> running a heavy VPN.
It is often more convenient than remembering IPs and keys. For occasional access there are just-in-time
permissions: you open access for yourself, for ten minutes, logged, and it closes on its own. The "port on
the fly" is a shortcut that looks free only because the bill arrives later, in someone else's name. Sustainable
convenience is built with the right tools, not by leaving holes.</p>
</details>
{{< /rawhtml >}}

With external exposure reduced, the next step is to rethink *internal* trust: being
"inside the network" is not enough to be trusted. That is [Zero Trust in the
cloud]({{< relref "post/segmentazione-zero-trust-cloud" >}}), next chapter.
