# PQL: a Prompt Query Language. Whitepaper


## Abstract

Requests to language models are written in free prose: long, inconsistent, and different every time for the same
intent. PQL is an ultra high level language (UHLL) for those requests. It names the things people ask models to do
(review, simplify, compare, prove, teach, simulate...) as a standard library of verbs, the way a programming language
names its functions, and writes them in notation close to formal logic and maths. A PQL line compiles, by a pure
function, into one full plain-English prompt. Version 0.2 adds the parts that make it a language for *processes*,
not only single requests: parallel branches, loops, conditionals, and macros, so one name or symbol can stand for an
entire flowchart.

## 1. The problem

1. **Same intent, different prompt.** Two people (or one person on two days) ask for the same review in different
   words and get differently shaped answers.
2. **Prose doesn't compose.** "Summarize this, then simplify it, then translate it, but do each file separately" is
   hard to write precisely in prose and easy to get subtly wrong.
3. **Good prompting is hidden knowledge.** The phrasing that makes a review useful (where, what, why it matters) lives
   in people's heads, not in a shared library.

## 2. Design principles

- **A library, like Python's.** Every verb has a code, a word, a category, a default output shape, and one exact
  meaning, written once in `stdlib.json`. The [Reference](reference.md) is generated from it.
- **Notation close to maths and logic.** `∀ ∃ ∈ → ∘ ≤ ≥ ≜` mean what they mean in maths. Every symbol also has a
  plain-keyboard form, so nobody needs special keys.
- **Deterministic where it can be.** Compiling is a pure function: no clock, no randomness, no model. The same PQL
  gives the same prompt, byte for byte, which the tests check.
- **Honest about what isn't.** The model's answer isn't deterministic, and PQL doesn't pretend it is (Section 6).
- **One normal form.** Every line has one canonical spelling (Tidy), so equal requests look equal.
- **Covers both sides.** Verbs come from what models can do *and* from what people ask for: the original list, a
  problem-solving rubric, learning and memory methods, combinatorics, group and game theory,
  naming standards, research methods, and maths and computation.

## 3. The language

A line is a **chain of steps**. A step is a verb with inputs and modifiers: `REV(@app.py)[bugs, sev≥high]`.

| Construct | Notation | Meaning |
|---|---|---|
| sequence | `A ▷ B` | B works on A's result |
| composition | `B ∘ A` | the same, in maths order |
| for each | `∀ x ∈ T : …` | every item, separately |
| exists | `∃ x ∈ T : …` | yes/no, then which |
| parallel | `A ‖ B` | both on the same input; the next step gets both |
| repeat | `X ↻ 3`, `X ↻ "until …"` | n rounds, or until a condition (capped at 10) |
| conditional | `C ? A : B` | after a yes/no step, one branch or the other |
| naming | `$r := …` | keep a result for later statements |
| definition | `NAME(x) ≜ …`, `⟦sym⟧ ≜ …` | a macro: one name for a whole process |
| output | `→ table` | the shape of the answer |

These constructs make a line a **flowchart**: sequence, branch, merge, loop and sub-process are exactly the parts of
one. `compile_pql(line)["flow"]` returns each line that way, one node per box.

## 4. The metalanguage: one symbol, a whole process

Macros are where PQL becomes a metalanguage. `RUBRIC(x) ≜ DCMP(x) ▷ ANLG ▷ BOUND ▷ WORK ▷ FIRST` turns a whole
problem-solving method into one word. Macros can use other macros, loops, branches and parallel steps, so a
library of them is a library of *processes*. Any symbol can be a name (`⟦⚡⟧`), which allows a notation where a single
glyph stands for a complex procedure. The standard library ships 13 macros; people define their own.

## 5. Vector embeddings

Embeddings fit PQL in three places. Honest status for each:

1. **The library as a map: OPEN, buildable.** Embed every verb's description to get a map of the language: similar
   verbs sit together, gaps in the map are verbs that are missing, and near-duplicates show up as overlapping points.
   This needs an embedding model running locally.
2. **Plain English to PQL: OPEN, buildable.** Embed a request ("make this shorter and easier for kids") and find the
   nearest verbs and modifiers (`SIMP`, `CUT`, `aud=kids`), which gives a suggested PQL line. Same model as (1).
3. **Verbs that work on embeddings: PARTIAL.** v0.2 adds `SIM`, `CLUS`, `NEAR` and `VEC`. Today they ask the AI to
   compare items by meaning, or to score items on named features (`VEC`). That's a model-made feature vector, not a
   trained embedding. Computing real embeddings would need the model from (1), plus a way for PQL to run a
   step on the computer instead of in a prompt.

## 6. What is and isn't solved

| Claim | Status |
|---|---|
| Same PQL, same prompt | SOLVED (tested byte for byte) |
| Every line has one canonical form | SOLVED for all v0.2 constructs (tested by round trip) |
| The model's answer is deterministic | not claimed: OPEN by nature; PQL fixes the request and the answer's shape |
| PQL saves tokens | PARTIAL: the compiled prompt is longer than the line; savings need the library taught to the model once and cached, then short lines sent. Not measured yet |
| Covers what people ask | WIP: 182 verbs in v1.0; the library grows from real use |
| Embeddings | see Section 5 |

## 7. Roadmap

1. **Run from the command line**: send the compiled prompt to a model and show the answer next to it.
2. **Token test**: teach a model the library once, send short lines, and measure the real saving.
3. **Embedding map and plain-English-to-PQL** (Section 5).
4. **Library review**, line by line, and growth from real use.
5. **Steps that run on the computer**, not in the prompt (sort, count, embed), mixed freely with prompt steps.


## References

- The [Reference](reference.md) (generated) and the [Guide](guide.md).
- `GRAMMAR.md`: the grammar. `pql/__init__.py`: the compiler. `tests/test_pql.py`: the tests.
