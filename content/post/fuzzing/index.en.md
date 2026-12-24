---
title: "Fuzzing: finding the bugs you didn't imagine"
description: "Tests cover the cases you foresee. Fuzzing generates random and malformed inputs by the million, guided by code coverage, to bring out crashes and defects nobody had thought of testing. How coverage-guided fuzzing works and how to integrate it continuously."
slug: "fuzzing"
date: 2026-05-12T09:00:00+02:00
lastmod: 2026-05-12T09:00:00+02:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - Fuzzing
    - Testing
keywords:
    - fuzzing
    - coverage-guided
    - AFL
    - libFuzzer
    - OSS-Fuzz
image: "cover-en.jpg"
toc: true
links:
  - title: "OSS-Fuzz"
    description: "Google's infrastructure for continuous fuzzing of open source."
    website: https://google.github.io/oss-fuzz/
  - title: "AFL++"
    description: "One of the most widely used coverage-guided fuzzers."
    website: https://github.com/AFLplusplus/AFLplusplus
---

## Why it matters

Every check seen so far ([SAST]({{< relref "post/sast-analisi-statica" >}}),
[DAST]({{< relref "post/dast-analisi-dinamica" >}}), [IAST]({{< relref "post/iast-e-rasp" >}})) looks for
problems we know how to describe. Unit tests check the cases we *imagine*. But
attackers live in the cases we have *not* imagined: the malformed input, the absurd length, the
impossible sequence. **Fuzzing** explores exactly that space, generating abnormal inputs by the million
and watching what breaks.

## From random input to guided coverage

Naive fuzzing throws random bytes and hopes for a crash: inefficient, because almost all
inputs are rejected right away by parsing. The step change is **coverage-guided fuzzing**: the
fuzzer watches *which code branches* each input triggers and keeps the inputs that explore new code,
mutating them to go deeper.

```mermaid
flowchart LR
    SEED[Initial corpus<br/>valid inputs] --> MUT[Mutate the input<br/>bit flip, splice]
    MUT --> RUN[Run the function<br/>under test]
    RUN --> COV{Covers new<br/>code?}
    COV -->|yes| KEEP[Add to corpus<br/>→ base for more mutations]
    COV -->|no| DROP[Discard]
    RUN -->|crash / hang| BUG[Save the input:<br/>reproducible bug]
    KEEP --> MUT
    style BUG fill:#fde2e4,stroke:#e63946
```

Guided by coverage, the fuzzer "learns" to get past validation checks and reach deep
into the code, finding in hours what random inputs would not find in years.

## What it finds

Fuzzing excels on code that *interprets untrusted input*: parsers, decoders, deserializers,
network protocols, file processing. It uncovers:

- **Crashes**: null dereferences, buffer overflows (in C/C++), unhandled exceptions.
- **Memory corruption**: powerful exploit vectors, detected if you combine fuzzing with
  *sanitizers* (ASan, UBSan) that make otherwise silent corruption visible.
- **Hangs and resource consumption**: inputs that send the app into a loop or exhaust memory (DoS).

## The fuzz target

The practical core is writing a small function that receives the fuzzer's bytes and passes them to the code to
be tested:

```c {hl_lines=[3]}
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    // the fuzzer provides 'data'; we pass it to the parser under test
    parse_config(data, size);   // ← if it crashes, we have a reproducible bug
    return 0;
}
```

The highlighted line is everything: you give the untrusted input to the critical function and let the fuzzer find
the input that breaks it. The same pattern exists for managed languages (Go `testing.F`, Jazzer for the
JVM, Atheris for Python).

## Continuous, not one-off

Fuzzing gives more over time: the longer it runs, the deeper it gets. That's why in DevSecOps it is
**continuous**: it runs in the background on a growing corpus, not in a single pipeline pass that
has to finish in five minutes. Projects like OSS-Fuzz demonstrate the model: 24/7 fuzzing, with bugs
that open tickets automatically. In CI you run a *short* regression fuzzing on the known corpus
(so as not to reintroduce already fixed crashes) and leave deep fuzzing to dedicated
infrastructure.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> fuzzing seems useful only for C/C++ code doing low-level parsing; does it make sense for a typical web app in a managed language?</summary>
<p>It does, but it changes what you find and where to point it. It's true that the richest harvest of fuzzing
(exploitable memory corruption) lives in C/C++, where a buffer overflow becomes an exploit; in a
managed language memory is protected by the runtime, so that class disappears. But the rest does not:
unhandled exceptions that become DoS or informative 500 errors, loops and allocations that exhaust
resources (a "zip bomb" or an input that makes a parser blow up in quadratic time), logic bugs in
deserializers, parsing differences between two libraries that lead to type confusion or validation
bypass. And above all it matters <em>where</em> you point it: not at business logic, but at every point where
the app swallows untrusted input and structures it: the endpoint accepting JSON or XML, the image
decoder, the parser of a proprietary format, the layer handling file uploads. There coverage-guided fuzzing
finds edge cases no hand-written test covers, because nobody thinks of a JSON
nested ten thousand levels or a numeric field with a value that overflows in a conversion. Moreover
the native dependencies under a managed app (a compression library, a codec) are often C/C++
in disguise, and there the classic harvest returns. The practical rule: if a component parses something
coming from outside, it is a candidate for fuzzing, whatever the language.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Fuzzing explores the space of inputs we did not imagine; guided by coverage, it learns to
reach deep and finds reproducible crashes and corruption, especially in parsers of untrusted
input. It is continuous by nature. With this we close the checks on code and behaviour. But the
software we ship is not just code: it is an *artifact* built by a chain of tools, and we need to be
able to trust that chain. The supply chain part begins, with the inventory of what
we ship: the SBOM, next chapter.
