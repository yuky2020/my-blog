---
title: "One administrator, someone else's network: tenant boundaries"
description: "A harmless configuration field can turn a shared server into a spy. Two real OpenSASE flaws, from DNS to OIDC login, and the right way to check an address."
slug: "opensase-confini-tenant"
date: 2026-12-23T13:09:00+01:00
lastmod: 2026-12-23T13:09:00+01:00
categories:
    - Security
    - Networking
tags:
    - OpenSASE
    - Zero Trust
    - OIDC
    - DNS
keywords:
    - SSRF
    - multi-tenant
    - DNS rebinding
    - confused deputy
    - isolamento tenant
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0063"
    description: "DNS zones forwarded through a Connector."
    website: https://yuky2020.github.io/opensase/adr/0063-dns-zones-through-a-connector/
  - title: "The address check"
    description: "The file oidcdial.go, about sixty lines."
    website: https://github.com/yuky2020/opensase/blob/main/internal/controlplane/oidcdial.go
  - title: "OWASP, preventing SSRF"
    description: "The reference cheat sheet on the subject."
    website: https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html
---

## The problem: tenants in the same building

A single OpenSASE installation can host several organisations, the **tenants**. Each has its own users, its
own rules and its own administrator, but the servers are the same.

The first boundary is obvious: whoever administers Acme must not read Globex's data. At the start not even
that was there. The first security test found that there was **a single administration token**, valid for
everyone. The next day each tenant had its own.

The second boundary is more devious, and concerns someone who is not on the tenant list: **whoever runs the
servers**.

## Flaw 1: a DNS server of your choice

A company has internal names, say `ad.example.com`, that only its own DNS server knows. So the administrator
can say: "for this zone, ask this other server". The one asking was the Edge.

Try reading the same sentence with different eyes. *A tenant's administrator picks an address, and the Edge
sends packets there and reports the answer.* And what if the address is `127.0.0.11`?

That is Docker's internal DNS on the machine **of whoever runs the service**. The customer could query it and
read the names on the operator's network.

```mermaid
flowchart LR
    A["Acme admin"] -- "DNS server:<br/>127.0.0.11" --> CP["Control Plane"]
    CP --> E["Shared Edge"]
    E -- "query" --> D[("Operator's<br/>internal DNS")]
    D -- "answer" --> E
    E -- "answer" --> A
    style D fill:#fde2e4,stroke:#e63946
```

The instructive part is that a defence already existed. The Edge has a list of forbidden addresses, and
device traffic respects it. But this query was not traffic from a device: the Edge itself was making it. The
check was on the front door, and this was the service entrance.

## Flaw 2: an identity provider of your choice

Same pattern, different component. A tenant can have its administrators sign in with the company's identity
provider, via OIDC. You just give its address, and the Control Plane connects to it to read the configuration
and keys.

*A tenant's administrator picks an address, and the Control Plane connects to it.* It is the same sentence.

This kind of flaw has a name: **SSRF**, *server-side request forgery*. The attacker cannot reach the internal
network, but persuades a server that can to knock on their behalf. In the cloud the favourite target is
`169.254.169.254`, the address from which a virtual machine can read its own credentials.

## How not to check an address

The first idea is to look at the text: if it says `10.0.0.5` or `localhost`, refuse. It takes a minute to get
around. I register a domain, point it to `10.0.0.5` and write the name.

The second idea is to resolve the name and check the result. Better, but there is still a hole. The program
resolves to check, then the HTTP library resolves **again** to connect. If the DNS is mine, I answer the first
question with a public address and the second with a private one. It is called [DNS rebinding]({{< relref "post/dns-rebinding-attacks" >}}).

There is also the case of redirects: the initial address is fine, but the response says "go to
`http://10.0.0.5`".

All three escapes have the same cause: you check one thing and use another. The solution is to check **at the
instant you connect**, on the address you are connecting to:

```go
d := &net.Dialer{Control: func(_, address string, _ syscall.RawConn) error {
	ap, err := netip.ParseAddrPort(address)
	if err != nil {
		return errOIDCAddrDisallowed
	}
	return checkOIDCAddr(ap.Addr(), allowPrivate)
}}
```

In Go the `Control` function is called after name resolution and before the connection. Whatever route the
request took, name, redirect or changing answer, it has to pass through here.

Whoever really does have an internal identity provider can allow it, but **the operator** decides, with a
startup option. Not the tenant. Link-local addresses, where the cloud credentials live, stay forbidden in any
case.

## For DNS, change who asks the question

With DNS an address check was not enough. Company DNS servers *are* on private addresses: forbidding them all
would have meant removing the feature.

The mistake was higher up. The customer's internal network belongs to the customer, not to the Edge. And the
component that lives out there already existed: it is the
[Connector]({{< relref "post/opensase-connector-ztna" >}}).

Now the question takes this route: client, Edge, Connector, company DNS server. If the tenant writes
`127.0.0.11`, it does not reach anyone else's network, and the Connector refuses that address anyway. Without
a Connector, the Edge accepts only public servers.

It cost an awkward change. Anyone forwarding zones to a private server now has to choose a Connector, and
until they do that zone does not resolve. The 1.1.0 notes flag it as "Action needed".

## Boundaries that leak information

You do not need to read someone else's data to learn something. Two more cases from the same project:

- **404, not 403.** If I ask for a tenant that is not mine, the answer is "does not exist", identical to the
  one for a made-up name. With a "forbidden" I could find out who the other customers are by trying names.
- **An error that was too kind.** When two subnets overlapped, the message explained with which device and
  which site. Useful, as long as the site does not belong to another tenant. Now it no longer says.

## What it does not cover

- **Traffic to public addresses.** A tenant can still make the Control Plane connect to a public server of
  their choice. That is unavoidable if they have to point to an identity provider.
- **The operator.** Whoever runs the servers has access to the machines and databases. These boundaries
  separate tenants from each other and protect the operator, they do not protect against the operator.
- **Those who do not upgrade.** The fixes are in 1.1.0. With an earlier version and several tenants, the
  problem is there.

## Lab

Three ways of checking an address, with a fake DNS. Save it as `ssrf.py`:

```python
import ipaddress

# A fake DNS: the name is harmless, the address is not
DNS = {
    "login.esempio.it": ["8.8.8.8"],
    "idp.attaccante.it": ["10.0.0.5"],
    "metadata.attaccante.it": ["169.254.169.254"],
}


def controllo_sul_nome(host):
    """Il controllo ingenuo: guarda solo la stringa."""
    try:
        return ipaddress.ip_address(host).is_global
    except ValueError:
        return host != "localhost"


def controllo_sull_indirizzo(host):
    """Guarda dove ci si collega davvero, dopo il DNS."""
    return all(ipaddress.ip_address(a).is_global for a in DNS[host])


for host in DNS:
    print(f"{host:24} nome: {'ok' if controllo_sul_nome(host) else 'no'}"
          f"   indirizzo: {'ok' if controllo_sull_indirizzo(host) else 'no'}")

# DNS rebinding: the first answer is public, the second is not
risposte = iter(["8.8.8.8", "10.0.0.5"])
risolvi = lambda: next(risposte)

if ipaddress.ip_address(risolvi()).is_global:      # check
    print("rebinding, due risoluzioni: mi collego a", risolvi())   # use

risposte = iter(["8.8.8.8", "10.0.0.5"])
ip = risolvi()                                      # a single resolution
if ipaddress.ip_address(ip).is_global:
    print("rebinding, una risoluzione: mi collego a", ip)
```

Run it with `python3 ssrf.py`:

```text
login.esempio.it         nome: ok   indirizzo: ok
idp.attaccante.it        nome: ok   indirizzo: no
metadata.attaccante.it   nome: ok   indirizzo: no
rebinding, due risoluzioni: mi collego a 10.0.0.5
rebinding, una risoluzione: mi collego a 8.8.8.8
```

The check on the name (`nome`) approves everything, including the address of the cloud credentials. The one on
the address (`indirizzo`) works, but the last two lines show that *what* you check is not enough: *when* you
check matters. With two resolutions (`due risoluzioni`) the program approves `8.8.8.8` and connects to
`10.0.0.5`.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> why not block these connections with the server's firewall?</summary>
<p>It is worth doing, as a second defence. On its own, though, it cannot tell who is asking: the Control Plane
has good reasons to reach its own database on a private address, and the firewall sees the same machine in
both cases. Only the program knows that this connection comes from a field written by a customer.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

The two flaws had the same shape: *someone writes an address, someone else connects to it*. It is worth
looking for it in your own systems. Webhooks, link previews, imports from a URL, remote avatars: every time a
user supplies an address and the server uses it, the question is whose network the connection starts from.

In the [next chapter]({{< relref "post/opensase-sni-ech" >}}) we go back to traffic: how does the Edge know which site you are visiting, if everything is
encrypted? The full map is on the [series page]({{< relref "post/opensase-la-serie" >}}).
