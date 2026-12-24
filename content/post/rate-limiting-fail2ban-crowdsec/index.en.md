---
title: "Rate limiting and automatic bans: nftables, fail2ban and CrowdSec"
description: "How to limit repeated attempts against an exposed service: token bucket in nftables, dynamic bans from logs with fail2ban, shared decisions with CrowdSec and the brute force time calculation."
slug: "rate-limiting-fail2ban-crowdsec"
date: 2026-11-23T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Firewall
    - Hardening
    - Linux
    - Attacks
keywords:
    - rate limiting
    - fail2ban
    - CrowdSec
    - nftables meter
    - brute force
    - HTTP 429
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "RFC 6585 — Additional HTTP Status Codes"
    description: "Defines the 429 Too Many Requests code and the Retry-After header for rate limiting."
    website: https://www.rfc-editor.org/rfc/rfc6585
  - title: "nftables wiki — Updating sets from the packet path"
    description: "Dynamic sets with timeout and limit to count and ban source addresses."
    website: https://wiki.nftables.org/wiki-nftables/index.php/Updating_sets_from_the_packet_path
  - title: "fail2ban — official repository"
    description: "Code and documentation for jails, filters and actions."
    website: https://github.com/fail2ban/fail2ban
  - title: "CrowdSec — documentation"
    description: "Architecture of the agent, bouncers and Central API for shared decisions."
    website: https://docs.crowdsec.net/
---

## Why it matters

Every service exposed on the Internet (SSH, a web login, an API) receives automated access attempts, every minute. A weak password or an API with no limits is only a matter of time. **Rate limiting** doesn't replace strong authentication ([phishing-resistant MFA]({{< relref "post/mfa-resistente-al-phishing" >}}), [SSH hardening]({{< relref "post/ssh-hardening" >}})), but it raises the cost of the attack and cuts log noise and load on the service. It sits alongside [SYN flood and SYN cookies]({{< relref "post/syn-flood-syn-cookies" >}}) and the [stateful firewall]({{< relref "post/stateful-firewalls-nftables" >}}).

## How it works

There are three layers, to be combined. **Kernel/firewall**: count new packets per source with a *token bucket* and drop the excess. **Log-driven**: a daemon reads application logs, recognises authentication failures and puts the IP in a ban set (fail2ban). **Shared reputation**: an agent such as CrowdSec detects abuse scenarios and distributes decisions to other nodes.

```mermaid
flowchart LR
    C[Client] --> F[nftables: per-source limit]
    F -->|within the limit| S[SSH/HTTP service]
    S --> L[(Application logs)]
    L --> D[fail2ban / CrowdSec agent]
    D -->|IP banned| B[nftables set with timeout]
    B --> F
    D -.->|signals| CAPI[Shared reputation]
```

The token bucket has capacity $b$ (burst) and refill rate $r$ tokens per second. In a window $T$ at most

$$N(T) = b + r\,T$$

requests get through. With $r = 6/\text{min} = 0{,}1/\text{s}$ and $b = 5$, in one hour you get at most $5 + 360 = 365$ attempts per source. (Careful: the firewall counts **connections**. SSH accepts up to `MaxAuthTries` passwords per connection, 6 by default: lowering it is part of the defence.) Against a space of $K$ candidate passwords, the expected time to exhaust it is $T \approx (K - b)/r$: with $K = 10^6$ you go from a few minutes (no limit, at thousands of attempts/s) to $\approx 10^7$ seconds, about 115 days, per single IP. A per-IP limit can be bypassed by spreading the attack over many addresses, though: that's why you also need the reputation layer.

## The attack

The traffic to contain is *credential stuffing* or brute force against a service. To **check your own defence** on a lab system you control, just generate lots of failed login attempts:

```bash
# Lab hosts only: 30 failed SSH connections in sequence (BatchMode sends no password)
for i in $(seq 1 30); do
  ssh -o BatchMode=yes -o ConnectTimeout=2 -o PreferredAuthentications=password \
      utente-finto@10.10.0.20 true 2>/dev/null
done

# Server side: what the log sees
journalctl -u ssh -n 20 --no-pager | grep -i "failed\|invalid"
```

Without protections, every attempt gets evaluated and ends up in the logs; the number of `Invalid user` lines is the metric to watch before and after the defence. `Failed password` lines only appear when the client actually sends a password.

## The defence

**1. Per-source limit in nftables**, with a dynamic set that bans for 10 minutes whoever goes over the threshold:

```nft {hl_lines=[2,3,9,10]}
table inet filter {
    set ssh_abusers {
        type ipv4_addr; flags dynamic, timeout; timeout 10m
    }
    chain input {
        type filter hook input priority 0; policy drop;
        ct state established,related accept
        iif lo accept
        tcp dport 22 ip saddr @ssh_abusers drop
        tcp dport 22 ct state new meter ssh_rate { ip saddr limit rate over 6/minute burst 5 packets } \
            add @ssh_abusers { ip saddr } drop
        tcp dport 22 accept
    }
}
```

**2. fail2ban** when the decision depends on the log content (wrong password, unknown user), which the firewall can't see:

```ini {hl_lines=[3,4,5]}
# /etc/fail2ban/jail.d/sshd.local
[sshd]
enabled  = true
maxretry = 4
findtime = 10m
bantime  = 1h
banaction = nftables-multiport
backend  = systemd
```

`bantime.increment = true` makes the ban longer for repeat offenders. Watch out for `ignoreip`: add your management IPs, so you don't lock yourself out.

**3. CrowdSec**: the agent applies *scenarios* to the logs and a *bouncer* (here for nftables) enforces the decisions, including the community ones.

```bash
sudo cscli collections install crowdsecurity/sshd crowdsecurity/nginx
sudo apt install crowdsec-firewall-bouncer-nftables
sudo cscli decisions list          # active bans
sudo cscli metrics                 # events read and scenarios triggered
```

**4. Application layer.** For HTTP, limit requests and answer with `429` and `Retry-After` ([RFC 6585](https://www.rfc-editor.org/rfc/rfc6585)):

```nginx
limit_req_zone $binary_remote_addr zone=login:10m rate=5r/m;
location /login {
    limit_req zone=login burst=5 nodelay;
    limit_req_status 429;
}
```

Two warnings. Behind NAT or a proxy many users share one IP: limit per account or per trusted header, not just per IP. And an automatic ban is a double-edged sword: if an attacker spoofs UDP source IPs or gets fake failures through, they can get legitimate users banned (see [BCP 38 anti-spoofing]({{< relref "post/anti-spoofing-bcp38-urpf" >}})). Send the bans to your [SIEM]({{< relref "post/siem-log-correlation" >}}) to review them.

## Lab

1. Start a VM with `sshd` and the nftables rules above. From the client run the loop of 30 attempts: after how many attempts is the connection dropped?
2. Check `nft list set inet filter ssh_abusers` and the element with its timeout.
3. Install fail2ban with the jail above, remove the nftables rules and repeat. How many `Invalid user` lines appear in the log before the ban? Compute $N(T)$ for $b=5$, $r=0{,}1/\text{s}$, $T=60$ s.

{{< rawhtml >}}
<details><summary>Solution</summary>
<p>With <code>burst 5</code> and <code>6/minute</code> the first 5 new connections get through, then the sixth in quick succession goes over the limit: the IP ends up in <code>ssh_abusers</code> with a 10-minute timeout and later packets are dropped. With fail2ban the ban fires after <code>maxretry = 4</code> failures within the <code>findtime</code> window: so the log shows about 4 <code>Invalid user</code> lines (a few more if the loop is faster than the log reading), then the IP is blocked. For the calculation: $N(60) = 5 + 0.1 \cdot 60 = 11$ requests at most in one minute.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

Rate limiting doesn't fix weak authentication, but it turns an attack of thousands of attempts per second into one of a few per minute, and repeat-offender IPs are out of the game. The practical combination is: a limit in the firewall, bans from logs with fail2ban or CrowdSec, application limits with `429`, and an eye on false positives.

**Next in the series:** another deep dive on the network perimeter · [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
