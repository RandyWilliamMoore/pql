# PQL Guide: how to use it

PQL (Prompt Query Language) is a short way to write a request to an AI. You write one line. PQL turns it into a full,
careful prompt. The same line always turns into the same prompt.

## The idea in one example

Instead of typing this to an AI:

> Go through every Python file in src, one at a time. Review each critically and list concrete problems: where each
> problem is, what is wrong, why it matters. Focus on bugs. Only include severity high or above. Answer as a markdown
> table, with no preamble.

you write this:

```
∀ f ∈ @src/*.py : REV(f)[bugs, sev≥high] → table
```

Read it left to right: **for each** file f **in** src/*.py, **review** f, focusing on **bugs**, severity **at least high**,
answer as a **table**.

## What it is for

1. **Ask an AI something, the short way.** Write a line, compile it with `pql "<line>"`, and paste the prompt into
   any AI chat, or send it from your own code with `pql.compile_pql(line)["prompt"]`.
2. **Use a ready-made process.** Macros like `RUBRIC`, `SHIP`, `MASTER` or `CHOOSEWELL` are whole methods in one
   word. Put a file or topic in the brackets, `RUBRIC(@problem.md)`, and run it.
3. **Write standing rules.** A file of rules (`ID ⊢ ...`) compiles to a "Standing rules" block an assistant can keep
   for a whole session. See [GRAMMAR.md](../GRAMMAR.md#standing-rules).
4. **Grow the language.** A new verb or macro is one entry in `pql/stdlib.json`; it becomes part of the library and
   the Reference.

Lines you rely on can go in a bench suite (`tests/<name>.json`, run with `python bench.py`), so if the language
changes later and the prompt shifts, you find out.

## The pieces, smallest first

| You write | It means |
|---|---|
| `SUM(@notes.md)` | summarize the file notes.md |
| `SUM(@notes.md)[len≤100w]` | ...in at most 100 words |
| `SUM(@notes.md) ▷ TRANS[lang=es]` | ...then translate the summary to Spanish |
| `SUM(@notes.md) → list` | ...answer as a bulleted list |
| `∀ f ∈ @docs/*.md : SUM(f)` | summarize each doc separately |
| `CHK(@plan.md)["has a deadline"] ? PLAN : ASK` | if it has a deadline, plan it; if not, ask questions |
| `(CRIT(@essay.md) ‖ STEEL(@essay.md)) ▷ SYNTH` | the critique and the best defence side by side, then a synthesis |
| `(FIX ▷ TEST) ↻ "all tests pass"` | fix and test, again and again, until the tests pass |
| `$a := SUM(@a.md)` then `CMP($a, @b.md)` | save a result and use it later |

Verbs can be written as codes (`REV`) or words (`review`), in any case. Every symbol has a plain-keyboard version:
`|>` for ▷, `->` for →, `<=` for ≤, `each x in` for ∀, `||` for ‖, `loop` for ↻, `::=` for ≜.

## Make your own words (macros)

One name can stand for a whole process. Define it once, then use it like any verb:

```
AUDITALL(x) ≜ REV(x)[bugs] ▷ FIX ▷ TEST ▷ DOC
∀ f ∈ @src/*.py : AUDITALL(f)
```

A symbol works as a name too: `⟦⚡⟧ ≜ SUM ▷ SIMP ▷ CUT`, then `⟦⚡⟧(@report.md)`.

The library already has 13 of these, like `RUBRIC` (a problem-solving rubric), `MASTER` (fast, memorable
learning), `SCIENCE`, `SHIP` and `CHOOSEWELL`. See the [Reference](reference.md#macros).

## What it can and can't do (honest status)

- **Same line, same prompt: SOLVED.** It's a pure function, tested byte for byte.
- **The AI's answer is not deterministic.** PQL fixes *what is asked* and *the shape of the answer*. It can't fix what
  the model writes.
- **Fewer tokens: PARTIAL.** The prompt PQL writes is longer than the PQL line. Tokens are only saved if the model
  learns PQL once (the library sent once and cached) and then gets short lines. That's on the roadmap, not proven yet.
- **Running the prompt: up to you.** PQL compiles; it does not call a model. Paste the prompt or send it from your code.

## Where to go next

- The [Reference](reference.md): every verb, symbol, macro, modifier and output type, each with the prompt it makes.
- The [Whitepaper](whitepaper.md): why PQL exists, how it works, and where it's going.
- [GRAMMAR.md](../GRAMMAR.md): the exact grammar.
