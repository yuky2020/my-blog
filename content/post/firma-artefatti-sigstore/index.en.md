---
title: "Signing artifacts with Sigstore"
description: "Signing software has always been the right thing and almost nobody did it: managing long-lived private keys was too much. Sigstore gets rid of the keys to guard with keyless signing and a tamper-evident public log. How cosign signs and verifies containers and SBOMs."
slug: "firma-artefatti-sigstore"
date: 2026-06-02T09:00:00+02:00
lastmod: 2026-06-02T09:00:00+02:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - Supply Chain
    - Sigstore
keywords:
    - Sigstore
    - cosign
    - keyless signing
    - Rekor
    - Fulcio
image: "cover-en.jpg"
toc: true
links:
  - title: "Sigstore"
    description: "Signing, verification and transparency for software artifacts."
    website: https://www.sigstore.dev/
  - title: "cosign"
    description: "The tool to sign and verify containers and artifacts."
    website: https://github.com/sigstore/cosign
---

## Why it matters

[SLSA]({{< relref "post/supply-chain-slsa" >}}) requires *signed* provenance, and the
[SBOM]({{< relref "post/sbom-trasparenza" >}}) is worth more if signed and tied to the artifact. But
cryptographic signing had a practical problem that made it rare: to sign you need a private
key, and guarding long-lived keys (rotation, revocation, HSMs, the risk of leaks) is a
burden almost no team took on. **Sigstore** removes exactly that burden.

## The idea: keyless signing

Sigstore lets you sign *without managing a long-lived private key*. The mechanism:

```mermaid
flowchart TD
    CI[CI pipeline<br/>OIDC identity] -->|prove who you are| F[Fulcio<br/>CA]
    F -->|certificate with very<br/>short life ~minutes| CI
    CI -->|signs the artifact<br/>with that cert| SIG[Signature]
    SIG -->|records signature+cert| R[Rekor<br/>public<br/>tamper-evident log]
    R --> V[Anyone can<br/>verify later]
    style R fill:#fde2e4,stroke:#e63946
```

1. The pipeline proves its identity via **OIDC** (e.g. "I am the GitHub Action of repo X").
2. **Fulcio**, a CA, issues a certificate with a *very short* life (minutes) bound to that identity.
3. The artifact is signed with that ephemeral certificate; the private key disappears right after.
4. The signature and certificate are recorded in **Rekor**, a public, append-only, tamper-evident
   log (the same principle as a transparency log).

No key to guard: identity replaces the long-lived key, and the certificate lives
too briefly to be worth stealing.

## Signing and verifying with cosign

In practice, from the pipeline:

```bash {hl_lines=[2,5]}
# keyless signing: the CI's OIDC identity becomes the signer
cosign sign --yes registry.io/app@sha256:abc...

# verification: accept only artifacts signed by the expected identity
cosign verify registry.io/app@sha256:abc... \
  --certificate-identity "https://github.com/org/repo/.github/workflows/release.yml@refs/heads/main" \
  --certificate-oidc-issuer "https://token.actions.githubusercontent.com"
```

Verification is the point that matters: not "is it signed?" but "is it signed **by the identity I expect**?".
An artifact signed by an unknown identity must be rejected exactly like an unsigned one. cosign
signs and verifies **SBOMs** and SLSA provenance **attestations** the same way,
attaching them to the image in the registry.

## Where it applies in the cycle

- **At release**: the pipeline signs the image, the SBOM and the provenance right after the build.
- **At the entrance**: the cluster's [admission control]({{< relref "post/admission-control" >}})
  verifies the signature and rejects whatever does not come from the expected identity. This is where signing stops
  being decorative and becomes an access control.

## The limit: a signature attests origin, not goodness

A valid signature says "this artifact really comes from who it says", not "this artifact has no
vulnerabilities". You can perfectly sign an image full of CVEs. Signing solves *authenticity and
integrity*, not *quality*: it must be combined with SCA, SBOM and policy, it does not replace them.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if signing uses the pipeline's OIDC identity instead of a key I hold, am I not just moving trust to GitHub/Fulcio/Rekor? What stops whoever compromises them from signing anything?</summary>
<p>You are moving trust, yes, but to components designed to be defensible and, above all,
<em>observable</em>, which changes the nature of the risk. First: trusting the OIDC identity is no
worse than before, it is better. With a long-lived private key the risk was a string that
could leak from a config file, a backup, a laptop, and stay valid for months without anyone
noticing; with keyless signing there is no persistent secret to steal, and the certificate
lives for minutes. An attacker would have to compromise the pipeline's identity <em>at the moment</em> of the
build, which is a CI/CD security problem you have anyway, signature or not. Second, and this is the point
of Rekor: every signature ends up in a public, append-only, tamper-evident log. If someone
managed to sign a malicious artifact with your identity, that signature would be <em>publicly
recorded</em>, with identity and time, visible to you and to anyone monitoring the log: an attack that is
non-repudiable and detectable, not a silent key theft you discover six months later. Third, verification
is constrained: you don't accept "any signature", you accept only the exact identity (that repo, that workflow,
that branch), so compromising "GitHub in general" is not enough, you need your precise identity.
It remains true that Fulcio and Rekor are roots of trust: if they are compromised at infrastructure level,
the model wobbles. But they are run as critical infrastructure, replicated and monitored, and you can also
run your own instances. The right comparison is not "zero trust against trust in Sigstore", it is "a fragile, silent
private key that you guard badly against an ephemeral identity recorded publicly":
the second moves trust onto something smaller, shorter in time and, decisively, verifiable after
the fact by everyone.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Sigstore makes signing practical by removing the keys to guard: ephemeral identity via Fulcio, public
log via Rekor, signing and verification of images, SBOMs and provenance with cosign. A signature attests
origin, not quality, and becomes a control only when someone *verifies* it at the entrance. With
verifiable artifacts in hand, the topic moves to where all this is orchestrated and where an
attacker would aim first: the CI/CD pipeline itself, next chapter.
