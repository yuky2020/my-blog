---
title: "Container image security"
description: "A container is as big as its base image, and every extra package is attack surface. Minimal and distroless images, vulnerability scanning, non-root users, multi-stage builds: how to ship small, verifiable, defensible containers."
slug: "container-image-security"
date: 2026-06-30T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - Container
    - Docker
keywords:
    - container security
    - distroless
    - image scanning
    - Trivy
    - multi-stage build
image: "cover-en.jpg"
toc: true
links:
  - title: "Trivy"
    description: "Vulnerability scanner for images, filesystems, and IaC."
    website: https://trivy.dev/
  - title: "Distroless"
    description: "Minimal base images, with no shell or package manager."
    website: https://github.com/GoogleContainerTools/distroless
---

## Why it matters

In the cloud-native world, the verifiable artifacts from the previous chapters are almost always
**container images**. And an image is not just your app: it is your app *plus* an operating system,
libraries, and utilities. Every package you include is code that can carry vulnerabilities and that an
attacker can use once inside. The guiding rule is simple: **the less there is in the image, the less
there is to attack**. This builds on the [container networking]({{< relref "post/container-networking" >}})
model we already covered; here we focus on the image itself as an attack surface.

## The weight of the base image

```mermaid
flowchart TD
    A["FROM ubuntu<br/>a full OS: shell,<br/>package manager, utilities"] --> A1["Large surface:<br/>many CVEs, tools<br/>useful to an attacker"]
    B["FROM distroless/static<br/>certificates, timezones<br/>and your app"] --> B1["Minimal surface:<br/>no shell,<br/>few/zero OS CVEs"]
    style A1 fill:#fde2e4,stroke:#e63946
    style B1 fill:#e8f0fe,stroke:#4361ee
```

An image based on a full Linux distribution drags in dozens or hundreds of packages your app never
uses, though an attacker gladly will: a shell to move around, `curl` to pull down payloads, a package
manager to install tools. A **distroless** image (or `scratch` for static binaries) contains only your
app and the bare minimum it needs: no shell means no `kubectl exec` into a shell, and far less to work
with after a compromise.

## Multi-stage builds

This is the mechanism that makes all of it practical: compile in a rich image, ship in a minimal one.

```dockerfile {hl_lines=[2,7,8]}
# build stage: has compiler, tools, dev dependencies
FROM golang:1.26 AS build
WORKDIR /src
COPY . .
RUN CGO_ENABLED=0 go build -o /app ./cmd/server

# final stage: ONLY the binary, on a minimal base, non-root user
FROM gcr.io/distroless/static:nonroot
COPY --from=build /app /app
USER nonroot
ENTRYPOINT ["/app"]
```

The highlighted lines are the whole point: the build tools stay in the `build` stage and never reach
production. The final image contains only the binary, runs as a **non-root** user, and has neither a
shell nor a package manager to exploit.

## Image vulnerability scanning

Beyond shrinking the image, you scan it. A scanner (Trivy, Grype) inspects the layers and finds CVEs in
OS packages and application dependencies. It is [SCA]({{< relref "post/sca-e-dipendenze" >}}) applied
to the assembled image, not just the manifest. You run it in two places:

- **In the pipeline**, as a post-build gate: blocks new critical risk.
- **In the registry**, continuously: a new CVE can affect an image already published, just like with an SBOM.

## The other golden rules

```text {hl_lines=[1,2]}
USER non-root        → mai processi come root nel container
tag immutabili       → riferire per digest (sha256), non per :latest mutabile
niente segreti       → mai chiavi nei layer (restano nella history dell'immagine!)
filesystem read-only → l'app non deve scrivere sulla propria immagine
.dockerignore        → non copiare .git, .env, chiavi nel contesto di build
```

Notice the parallel with secrets: a secret copied into a layer stays in the image *forever*, just like
in Git history. Treat the image with the same care as the repository.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> don't distroless images without a shell make production debugging a nightmare? When something breaks I can't even open a shell in the container.</summary>
<p>That is a real trade-off, and the answer is that the very thing that makes debugging inconvenient for
you is what makes life harder for an attacker, except today you no longer have to choose between the two.
Start with why having no shell is a good thing: the vast majority of post-exploitation techniques assume
you have a shell inside the container to explore, `curl`/`wget` to download the next stage, and a package
manager to install tools. Removing them does not stop a determined attacker, but it sharply raises the
cost and noise of every move they make, and completely neutralizes automated payloads that rely on
`/bin/sh` being there. Giving that up for debugging convenience means leaving weapons lying around the
house. That said, debugging is not compromised: modern runtimes provide <em>ephemeral debug containers</em>
(in Kubernetes, <code>kubectl debug</code> with <code>ephemeral containers</code>), which attach a
temporary container packed with tools to the running pod, sharing its network and, with <code>--target</code>, its
processes, without those tools ever living in the production image. You get a shell when you need it,
where you need it, and it disappears when you are done while the image stays minimal. On top of that,
distroless discipline pushes you toward better debugging upstream: structured logging, metrics, and
health endpoints instead of manual shell inspection, which is how you have to run systems at scale
anyway. So yes, you change habits, but you do not lose capability. You move the debugging tools out of
the image and bring them in only when needed, getting both operability and a minimal attack surface.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A secure image is small by design: distroless or scratch via multi-stage builds, non-root user, no
secrets in layers, referenced by digest, and scanned both in the pipeline and in the registry. The less
it contains, the less it hands an attacker. The image is only half the story, though: once it is running
in the cluster, *how* it runs matters just as much. Kubernetes hardening is up in the next chapter.
