---
title: "The right edit in the wrong function"
description: "Changing line 5 works until someone adds a line above it. Why coding agents quote the text to replace, and require it to be unique."
slug: "agente-modificare-file"
date: 2026-12-24T08:45:00+01:00
lastmod: 2026-12-24T08:45:00+01:00
categories:
    - AI
tags:
    - "Agents"
    - "Programming"
    - "Python"
keywords:
    - "coding agents"
    - "file editing"
    - "search and replace"
    - "patch"
image: "cover-en.jpg"
toc: true
links:
  - title: "diff"
    description: "How to describe a change along with its context."
    website: https://en.wikipedia.org/wiki/Diff
---

## The problem: line 5 has moved

The agent reads a file and decides to change line 5. Meanwhile another tool, or you, adds an `import` at the top. Line 5 is now a different line. The edit lands in the wrong place, and the program **still compiles**.

That is the worst kind of bug: the one that does not complain.

## Three ways to say "here"

- **Rewrite the entire file.** Simple, but over a thousand lines it takes time, and the model can drop a chunk along the way.
- **Give the line number.** Short, but fragile. On top of that, models are bad at counting.
- **Quote the text to replace.** A bit longer, but it checks itself.

```mermaid
flowchart LR
    M["ico:ingranaggi Old text<br/>and new text"] --> Q{"How many times<br/>does it appear?"}
    Q -- "once" --> S["ico:ok Replace"]
    Q -- "zero" --> R["ico:stop Re-read the file"]
    Q -- "two or more" --> A["ico:stop Quote more context"]
```

The rule is strict: the text must appear **exactly once**. Zero means the file changed, or the model remembers it wrong. Two means the request is ambiguous. In both cases the tool refuses and explains why.

## Lab

Two nearly identical functions and a file shifting underfoot. Save this as `modifica.py`:

```python
FILE = """def saluta(nome):
    print("Ciao", nome)

def congeda(nome):
    print("Ciao", nome)
"""

def per_riga(testo, numero, nuovo):
    righe = testo.split("\n")
    righe[numero - 1] = nuovo
    return "\n".join(righe)

def per_testo(testo, vecchio, nuovo):
    n = testo.count(vecchio)
    if n != 1:
        raise ValueError(f"il testo da cambiare compare {n} volte, non una")
    return testo.replace(vecchio, nuovo)

def compila(testo):
    try:
        compile(testo, "app.py", "exec")
        return "compila"
    except SyntaxError as e:
        return f"rotto: {e.msg}"

# The agent read the file. Meanwhile someone adds two lines at the top.
adesso = "import sys\n\n" + FILE
print("per riga:  ", compila(per_riga(adesso, 5, '    print("Addio", nome)')))
print("   ora congeda() dice:", adesso.split("\n")[6].strip(), "(non e' cambiata)")

for vecchio in ('print("Ciao", nome)',
                'def congeda(nome):\n    print("Ciao", nome)',
                'def congeda(nome):\n  print("Ciao", nome)'):
    try:
        nuovo = per_testo(adesso, vecchio, vecchio.replace("Ciao", "Addio"))
        print("per testo: ", compila(nuovo), "-", nuovo.strip().split("\n")[-1].strip())
    except ValueError as e:
        print("per testo:  rifiutato,", e)
```

Run it with `python3 modifica.py`:

```text
per riga:   compila
   ora congeda() dice: print("Ciao", nome) (non e' cambiata)
per testo:  rifiutato, il testo da cambiare compare 2 volte, non una
per testo:  compila - print("Addio", nome)
per testo:  rifiutato, il testo da cambiare compare 0 volte, non una
```

The line-number edit compiles and ends up inside `saluta`, which now says hello twice. The function that needed fixing is untouched. No error anywhere.

The text-based edit rejects the first request, because that line appears twice. It accepts the second one, which also quotes the function name. And it rejects the third one over two missing spaces. It looks pedantic, but that is the point: if the model does not remember the spaces, it might not remember the rest either.

## The details that save you

- **Say what went wrong.** "Appears twice" lets the model fix it on the next turn. "Error" does not.
- **Read before writing.** Many tools refuse to edit a file that the agent has not read recently.
- **Check immediately.** After every edit, run a compiler or a test. It is the same check from the chapter on twenty steps.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Why not search for the closest matching text instead of rejecting?</summary>
<p>Some tools do that, and it is convenient with small models. The price is that every now and then it picks the wrong spot, silently. If you use it, at least show what was actually changed.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A good tool for agents does not try to guess what they meant. It fails early, fails clearly, and gives the model a chance to try again.

Now the agent has everything. The most uncomfortable question remains: does it work? In the [next chapter]({{< relref "post/agente-voto" >}}) we give it a grade, and find out how easy it is to get that grade wrong.

The full map is on the [series page]({{< relref "post/agenti-in-casa-la-serie" >}}).
