---
title: "Web Application Firewall and OWASP CRS: filtering HTTP where the network firewall can't reach"
description: "A stateful firewall sees ports and flows, not the content of an HTTP request. How a WAF works, how to sneak a SQL injection past it, how to configure ModSecurity/Coraza with OWASP Core Rule Set and how anomaly scoring works."
slug: "web-application-firewall-owasp-crs"
date: 2026-10-16T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Firewall
    - Attacks
    - Hardening
keywords:
    - WAF
    - ModSecurity
    - Coraza
    - OWASP Core Rule Set
    - SQL injection
    - anomaly scoring
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "OWASP Core Rule Set"
    description: "The generic open source rule set for ModSecurity and compatible WAFs, with documentation on anomaly scoring and paranoia levels."
    website: https://coreruleset.org/
  - title: "Coraza WAF"
    description: "Open source implementation in Go, compatible with SecLang syntax and with the CRS."
    website: https://coraza.io/
  - title: "OWASP Top 10"
    description: "The list of application risk categories (injection, broken access control...) that a WAF tries to mitigate."
    website: https://owasp.org/www-project-top-ten/
  - title: "RFC 9110 — HTTP Semantics"
    description: "The definition of methods, headers and request semantics that the WAF has to interpret the way the backend does."
    website: https://www.rfc-editor.org/rfc/rfc9110
---

## Why it matters

A [stateful firewall]({{< relref "post/stateful-firewalls-nftables" >}}) decides on IP, port and connection
state. A `GET /search?q=' OR 1=1--` to port 443 looks to it identical to an innocent search: same TCP
flow, same allowed port. Even an [IDS/IPS]({{< relref "post/ids-ips-suricata" >}}) sees the traffic only if it manages to decrypt it.

The **Web Application Firewall (WAF)** works at layer 7, **after** TLS termination: it inspects method, URI, headers and body
and applies rules to the content. It doesn't replace secure code (SQL injection is solved with parameterised queries),
but it's a useful buffer: *virtual patching* of a known vulnerability while you wait for the fix, blocking automated noise, uniform logging.

## How it works

The WAF sits in front of the application as a reverse proxy or web server module (ModSecurity, Coraza). Rules are written
in **SecLang** and evaluated in phases: request headers, body, response headers, response body, logging.

```mermaid
flowchart LR
    C[Client] --> T[TLS termination]
    T --> P1[Phase 1: headers]
    P1 --> P2[Phase 2: body]
    P2 --> S{Score >= threshold?}
    S -- no --> A[Application]
    S -- yes --> B[403 + audit log]
    A --> P4[Phase 3-4: response]
    P4 --> C
```

The **Core Rule Set (CRS)** doesn't block on the first rule that fires: it uses **anomaly scoring**. Each rule adds points
(critical = 5, error = 4, warning = 3, notice = 2) and only at the end of the phase is the total compared with the threshold:

$$S = \sum_{i=1}^{n} w_i \cdot m_i \qquad \text{blocco se } S \ge T$$

where $m_i \in \{0,1\}$ says whether rule $i$ fired and $w_i$ is its weight. With $T=5$ a single critical rule is enough;
raising $T$ reduces false positives but lets through attacks that pile up few points. The **paranoia level** (1–4)
instead decides *how many* rules are active: level 1 is the compromise for production, the higher ones are stricter.

## The attack

A signature-based WAF is bypassed by changing the form without changing the semantics for the database. First the basic request, blocked:

```bash
curl -s -o /dev/null -w "%{http_code}\n" \
  "https://shop.example.org/search?q=1'%20UNION%20SELECT%20username,password%20FROM%20users--"
# 403
```

Then the classic variants: inline comments instead of spaces, alternating case, double URL encoding, duplicated parameters
(HTTP Parameter Pollution), a body in a format the WAF doesn't decode the way the backend does.

```bash
# MySQL comments instead of spaces + case mixing
curl -s "https://shop.example.org/search?q=1'/**/UnIoN/**/SeLeCt/**/username,password/**/FROM/**/users--"

# double encoding: the WAF decodes once, the application twice
curl -s "https://shop.example.org/search?q=1%2527%2520OR%25201%253D1--"
```

The lesson is the same as for [DNS tunneling]({{< relref "post/dns-tunneling-detection" >}}): if the defender interprets
traffic differently from the recipient, there's a blind spot. A serious attacker doesn't try payloads at random:
they fingerprint the WAF and look for parsing divergences. And the WAF doesn't cover what isn't readable HTTP: business logic,
`IDOR`, stolen credentials.

## The defence

An example with ModSecurity v3 (or Coraza) on nginx: engine on, CRS included, explicit thresholds.

```apache {hl_lines=[2,3,9,10,11]}
# modsecurity.conf
SecRuleEngine On
SecRequestBodyAccess On
SecAuditEngine RelevantOnly
SecAuditLog /var/log/modsec_audit.json
SecAuditLogFormat JSON

# crs-setup.conf
SecAction "id:900110,phase:1,pass,t:none,nolog,\
  setvar:tx.inbound_anomaly_score_threshold=5,\
  setvar:tx.blocking_paranoia_level=1"
Include /etc/crs/rules/*.conf
```

The right rollout is gradual: start with `SecRuleEngine DetectionOnly`, read the audit log for a week or two,
write the **exclusions** for false positives (a WYSIWYG editor sending legitimate HTML will trigger), then switch to `On`.

```apache
# must be loaded BEFORE "Include /etc/crs/rules/*.conf", otherwise it has no effect
# targeted exclusion: the editor's "body" field must not be checked by XSS rule 941100
SecRule REQUEST_URI "@beginsWith /admin/post" \
  "id:1001,phase:1,pass,nolog,\
  ctl:ruleRemoveTargetById=941100;ARGS:body"
```

Other measures that make the WAF more useful: **rate limiting** per IP and per endpoint (login, search), *positive* rules (allowlists of methods and content types
for APIs) alongside signatures, and sending the audit log to the [SIEM]({{< relref "post/siem-log-correlation" >}}) to correlate
repeated blocks from the same IP with other signals. The WAF doesn't see east-west traffic: for that you need
[microsegmentation]({{< relref "post/network-microsegmentation" >}}) and [mTLS]({{< relref "post/mtls-service-to-service" >}}).

## Lab

With Docker: an nginx+ModSecurity container with CRS in front of a vulnerable app (DVWA, for example).

1. Start with `SecRuleEngine DetectionOnly` and throw `' OR 1=1--` at a parameter. What do you see in the audit log?
2. Switch to `On` and repeat: what HTTP code do you get? What score is reported?
3. Try the variant with inline comments (`/**/`) and double encoding. Does CRS at paranoia level 1 stop them?
4. Raise `blocking_paranoia_level` to 2 and browse the application normally: do false positives appear?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li>In <code>DetectionOnly</code> the request goes through (200) but the audit log contains the rules that fired (942xxx family for SQLi) and the total score: this is the tuning phase.</li>
<li>With <code>On</code> you get <code>403</code>; the log reports the <em>inbound anomaly score</em> at 5 or more, the sum of the points of the 942xxx rules that fired.</li>
<li>CRS normalises (<code>t:urlDecodeUni</code>, <code>t:removeComments</code>, <code>t:lowercase</code>) and usually stops inline comments and case mixing. Double encoding depends on how many times the WAF decodes compared with the application: if the backend decodes twice and the WAF once, the payload can get through. That's the parsing divergence described above.</li>
<li>Yes, typically on forms with free text or JSON: each false positive is solved with a targeted exclusion (<code>ruleRemoveTargetById</code>), not by disabling the rule everywhere.</li>
</ol>
</details>
{{< /rawhtml >}}

## Conclusion

A WAF adds visibility and time, not structural security: it lowers the noise, allows virtual patching and produces useful
logs, but a motivated attacker looks for the divergence between how the WAF and the application interpret the request. Keep it in
`DetectionOnly` until you know your false positives, measure the score, pair it with parameterised queries, rate limiting and
monitoring. Consider allowlists for APIs: they're more robust than any list of signatures.

**Further reading:** [Stateful firewall with nftables]({{< relref "post/stateful-firewalls-nftables" >}}) · [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
