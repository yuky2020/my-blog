---
title: "SBOM: the software bill of materials"
description: "You can't protect what you don't know you have. The Software Bill of Materials lists every component of what you ship, so when a new CVE comes out you know in minutes whether it affects you. SPDX and CycloneDX formats, how to generate it and how to actually use it."
slug: "sbom-trasparenza"
date: 2026-05-19T09:00:00+02:00
lastmod: 2026-05-19T09:00:00+02:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - SBOM
    - Supply Chain
keywords:
    - SBOM
    - SPDX
    - CycloneDX
    - software bill of materials
    - transparency
image: "cover-en.jpg"
toc: true
links:
  - title: "CycloneDX"
    description: "OWASP standard for the Software Bill of Materials."
    website: https://cyclonedx.org/
  - title: "SPDX"
    description: "The ISO standard for describing software components."
    website: https://spdx.dev/
---

## Why it matters

When Log4Shell came out, the question that paralysed thousands of companies wasn't "how do we fix it?" but
"**where do we have it?**". Without an inventory, answering took weeks of manual hunting.
[SCA]({{< relref "post/sca-e-dipendenze" >}}) finds CVEs in dependencies, but it assumes you know *what* runs
in production. The **SBOM (Software Bill of Materials)** is that inventory: the bill of materials of every
component in what you ship.

## What it is, concretely

An SBOM is a structured, machine-readable document that lists, for each artefact:

```text {hl_lines=[2,3]}
For each component:
  - name and exact VERSION        ← the key to match CVEs
  - unique identifier (PURL)      ← pkg:npm/lodash@4.17.21
  - hash / checksum               ← integrity
  - licence                       ← legal compliance too
  - relationships (who depends on whom)
```

Two standards dominate: **SPDX** (ISO, born around licence compliance) and **CycloneDX** (OWASP, born with
security in mind). Both are fine; what matters is generating it in a standard format, not in a hand-made
spreadsheet.

## Where and how to generate it

The SBOM is generated **in the pipeline**, at build time, when you know exactly what goes into the artefact.
Generating it afterwards means guessing.

```mermaid
flowchart LR
    SRC[Source + lockfile] --> BUILD[Build in CI]
    BUILD --> ART[Artefact<br/>container / binary]
    BUILD --> GEN[SBOM generator<br/>e.g. Syft]
    GEN --> SBOM[SBOM<br/>CycloneDX/SPDX]
    SBOM -->|signed and attached<br/>to the artefact| REG[(Registry)]
    ART --> REG
    style SBOM fill:#fde2e4,stroke:#e63946
```

Key point: the SBOM must be **attached to the artefact and signed**, so it travels with it and can be verified
(we'll see this with [Sigstore]({{< relref "post/firma-artefatti-sigstore" >}})). An SBOM living in a folder
disconnected from the artefact it describes loses half its value.

## Actually using it

An SBOM that is archived and never consulted is compliance theatre. The value is in using it:

- **CVE response**: a vulnerability comes out in `libxyz 1.4`? A query over the archived SBOMs tells you in
  minutes *which* services contain it. The Log4Shell hunt becomes a filter.
- **Admission policy**: admission control can reject an image *without* an SBOM or with forbidden components
  (incompatible licences, blocklisted packages).
- **Continuous monitoring**: SBOMs get re-scanned against updated databases, so you discover *new* CVEs in
  software that has been in production for months.

## The honest limit: depth

An SBOM is only as good as the generator that produces it. Some components slip through: static binaries,
dependencies included by hand, generated code. The SBOM isn't a magic truth, it's a *measure* of your
visibility, and the first step to improve it is seeing where it's incomplete.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if SCA already scans dependencies and finds CVEs, why also produce and archive an SBOM? Isn't that duplicated information?</summary>
<p>They overlap on the input (both start from the list of components) but answer two different questions at
two different moments, and having only one leaves the other uncovered. SCA is an analysis you run
<em>now</em>, in the pipeline, and it tells you "this artefact, today, contains these known CVEs": it's
point-in-time and tied to the build. The SBOM is a <em>persistent, queryable inventory</em> that outlives the
build and travels with the artefact into production. The difference shows in the case that matters most: a CVE
that <em>didn't exist</em> when you built. SCA back then couldn't find it, because the database didn't know it
yet. Six months later the next Log4Shell comes out: with SCA alone you'd have to rebuild or re-scan every
artefact to know who's hit, assuming you still know exactly what runs where. With SBOMs archived and indexed,
instead, you run a query ("who contains libxyz below 1.5?") and have the list in minutes, without touching the
builds. The SBOM also serves things SCA doesn't cover: verification at the door (admission control rejects what
has no SBOM or has forbidden components), licence compliance, and provenance. The right way to see them: SCA
is the <em>action</em> of looking for vulnerabilities, the SBOM is the <em>data</em> that makes that search
possible forever, even for CVEs that hadn't been discovered yet. They feed each other.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

The SBOM is the software's bill of materials: you know what you ship, so you know in minutes whether a new CVE
affects you. It's generated at build time, signed, travels with the artefact and is queried over time. But
knowing *what* is inside an artefact isn't enough if we can't trust *how* it was built. An attacker who
compromises the pipeline can inject code without touching the source. Defending the build chain is the next
topic: SLSA, next chapter.
