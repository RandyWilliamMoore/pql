# PQL Standard Library Reference (v1.0)

Prompt Query Language: one short line compiles to one full, exact prompt. This page lists everything the language has, the way the Python docs list the standard library. It is generated from `stdlib.json` by `make_docs.py`, so it always matches the language. New to PQL? Start with the [Guide](guide.md). Why it exists: the [Whitepaper](whitepaper.md).

**182 verbs** in 13 categories · **13 standard macros** · **28 modifiers** · **16 output types**

## Contents

1. [Syntax: the pieces of a line](#syntax)
2. [Verbs, by category](#verbs)
   - [analysis](#cat-analysis) (16)
   - [transform](#cat-transform) (17)
   - [generate](#cat-generate) (12)
   - [decide](#cat-decide) (7)
   - [logic](#cat-logic) (9)
   - [meta](#cat-meta) (5)
   - [learn](#cat-learn) (12)
   - [math](#cat-math) (16)
   - [compute](#cat-compute) (24)
   - [research](#cat-research) (14)
   - [build](#cat-build) (14)
   - [solve](#cat-solve) (9)
   - [govern](#cat-govern) (27)
3. [Standard macros](#macros)
4. [Modifiers](#modifiers)
5. [Output types](#outputs)
6. [Units](#units)

<a id="syntax"></a>
## 1. Syntax: the pieces of a line

### a step  `VERB(inputs)[modifiers]`

One action from the library, on its inputs, shaped by its modifiers.

- ASCII: `verb words work too: review(@a)`
- Example: `REV(@app.py)[bugs, sev≥high]`

<details><summary>The prompt it compiles to</summary>

```text
Task: review.
Step:
1. Review (REV): [on the file `app.py`] Review it critically and list concrete problems. For each: where it is, what is wrong, why it matters. Focus on: bugs. Only include severity at least high.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

### then  `▷`

The next step works on the result of this one.

- ASCII: `|>  or  >>`
- Example: `SUM(@notes.md) ▷ SIMP`

<details><summary>The prompt it compiles to</summary>

```text
Task: summarize → simplify.
Steps (each step works on the result of the step before):
1. Summarize (SUM): [on the file `notes.md`] Summarize it: the main points only.
2. Simplify (SIMP): Simplify it: same meaning, fewer and plainer words, nothing important lost.
Output: plain prose. Return only the output, with no preamble.
```

</details>

### compose  `∘`

Maths order: f ∘ g runs g first, then f.

- ASCII: `<<`
- Example: `SIMP ∘ SUM(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: summarize → simplify.
Steps (each step works on the result of the step before):
1. Summarize (SUM): [on the file `notes.md`] Summarize it: the main points only.
2. Simplify (SIMP): Simplify it: same meaning, fewer and plainer words, nothing important lost.
Output: plain prose. Return only the output, with no preamble.
```

</details>

### output type  `→`

The shape of the answer (table, list, json, ...).

- ASCII: `->`
- Example: `REV(@a) → table`

<details><summary>The prompt it compiles to</summary>

```text
Task: review.
Step:
1. Review (REV): [on the file `a`] Review it critically and list concrete problems. For each: where it is, what is wrong, why it matters.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

### for each  `∀ x ∈ T :`

Do the steps for every item in T, separately, labelled.

- ASCII: `each x in T :`
- Example: `∀ f ∈ @src/*.py : REV(f)`

<details><summary>The prompt it compiles to</summary>

```text
Task: review.
Do the steps below for each item (f) in all files matching `src/*.py`, separately. Label each result with its item.
Step:
1. Review (REV): [on the current item (f)] Review it critically and list concrete problems. For each: where it is, what is wrong, why it matters.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

### is there any  `∃ x ∈ T :`

Yes or no: does at least one item pass? Then which.

- ASCII: `any x in T :`
- Example: `∃ f ∈ @docs/*.md : CHK(f)["has a deadline"]`

<details><summary>The prompt it compiles to</summary>

```text
Task: check.
Decide whether at least one item (f) in all files matching `docs/*.md` satisfies the steps below. Answer yes or no first, then name every item that does.
Step:
1. Check (CHK): [on the current item (f)] Check whether it meets the condition. Specifically: has a deadline.
Output: the word yes or no on the first line, then one line saying why. Return only the output, with no preamble.
```

</details>

### at the same time  `A ‖ B`

Run both on the same input, separately; the next step gets both results, labelled.

- ASCII: `A || B`
- Example: `(CRIT(@essay.md) ‖ STEEL(@essay.md)) ▷ SYNTH`

<details><summary>The prompt it compiles to</summary>

```text
Task: critique → steelman → synthesize.
Steps (each step works on the result of the step before):
1. Do these separately, each on the input given after this prompt; then pass all of their results on, labelled:
  1a.1. Critique (CRIT): [on the file `essay.md`] Critique it: its strongest and weakest points, with reasons.
  1b.1. Steelman (STEEL): [on the file `essay.md`] Give the strongest, fairest version of the other side's argument.
2. Synthesize (SYNTH): Synthesize the inputs into one new idea that none of them states alone.
Output: plain prose. Return only the output, with no preamble.
```

</details>

### repeat  `↻ n   or   ↻ "until"`

Repeat a step or (group) n times, or until a condition holds (at most 10 rounds).

- ASCII: `loop 3   or   loop "until"`
- Example: `(FIX ▷ TEST) ↻ "all tests pass"`

<details><summary>The prompt it compiles to</summary>

```text
Task: fix → tests.
Steps (each step works on the result of the step before):
1. Repeat these until all tests pass (at most 10 rounds; say how many it took), each round working on the result of the round before (the first on the input given after this prompt):
  1.1. Fix (FIX): [on the result of the round before] Fix the errors in it and change nothing else. Then list each fix in one line.
  1.2. Tests (TEST): Write tests for it: normal cases, edge cases and failure cases.
Output: code only, in one fenced code block. Return only the output, with no preamble.
```

</details>

### if / else  `? yes : no`

After a yes/no step: do one branch if yes, the other if no (no else = stop).

- ASCII: `? yes : no`
- Example: `CHK(@a)["has tests"] ? REV : TEST`

<details><summary>The prompt it compiles to</summary>

```text
Task: check → review → tests.
Steps (each step works on the result of the step before):
1. Check (CHK): [on the file `a`] Check whether it meets the condition. Specifically: has tests.
2. If the step before answered yes, do:
  2y.1. Review (REV): [on what the step before worked on] Review it critically and list concrete problems. For each: where it is, what is wrong, why it matters.
   Otherwise, do:
  2n.1. Tests (TEST): [on what the step before worked on] Write tests for it: normal cases, edge cases and failure cases.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

### group  `( ... )`

Treat several steps as one, so ‖ ↻ ∘ act on all of them.

- ASCII: `( ... )`
- Example: `(SUM ▷ SIMP) ↻ 2`

<details><summary>The prompt it compiles to</summary>

```text
Task: summarize → simplify.
Steps (each step works on the result of the step before):
1. Repeat these 2 times, each round working on the result of the round before (the first on the input given after this prompt):
  1.1. Summarize (SUM): [on the result of the round before] Summarize it: the main points only.
  1.2. Simplify (SIMP): Simplify it: same meaning, fewer and plainer words, nothing important lost.
Output: plain prose. Return only the output, with no preamble.
```

</details>

### name a result  `$n := ...`

Save a statement's result; later statements use it as $n.

- ASCII: `$n := ...`
- Example: `$s := SUM(@a.md); CMP($s, @b.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task 1: summarize.
Step:
1. Summarize (SUM): [on the file `a.md`] Summarize it: the main points only.
Output: plain prose. Return only the output, with no preamble.
Call this result R1; later tasks refer to it by that name.

Task 2: compare.
Step:
1. Compare (CMP): [on result R1 and the file `b.md`] Compare the inputs point by point: what is the same, what differs, and which is better for what.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

### define  `NAME(x) ≜ ...`

A macro: one new name (or ⟦symbol⟧) for a whole process. Use it like a verb.

- ASCII: `NAME(x) ::= ...`
- Example: `AUDITALL(x) ≜ REV(x)[bugs] ▷ FIX ▷ TEST`

<details><summary>The prompt it compiles to</summary>

```text
(Only definitions so far: use a defined name in a line below them.)
```

</details>

### symbol name  `⟦name⟧`

Any symbols or words in ⟦ ⟧ can name a macro, so one symbol can stand for a whole process.

- ASCII: `⟦name⟧`
- Example: `⟦⚡⟧ ≜ SUM ▷ SIMP ▷ CUT`

<details><summary>The prompt it compiles to</summary>

```text
(Only definitions so far: use a defined name in a line below them.)
```

</details>

### modifiers  `[ ... ]`

Shape a step: name=value, name≤value, a bare word (focus), or a "free instruction".

- ASCII: `[ ... ]`
- Example: `SUM(@a)[len≤100w, aud="kids"]`

<details><summary>The prompt it compiles to</summary>

```text
Task: summarize.
Step:
1. Summarize (SUM): [on the file `a`] Summarize it: the main points only. Keep it at most 100 words. Write for: kids.
Output: plain prose. Return only the output, with no preamble.
```

</details>

### a file  `@path`

A file input; * matches many files.

- ASCII: `@"path with spaces"`
- Example: `REV(@src/*.py)`

<details><summary>The prompt it compiles to</summary>

```text
Task: review.
Step:
1. Review (REV): [on all files matching `src/*.py`, taken together] Review it critically and list concrete problems. For each: where it is, what is wrong, why it matters.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

### the input  `_`

Whatever is pasted after the prompt.

- ASCII: `_`
- Example: `PLAN(_)[n≤7]`

<details><summary>The prompt it compiles to</summary>

```text
Task: plan.
Step:
1. Plan (PLAN): [on the input given after this prompt] Make a step-by-step plan to do it: each step concrete, in order, with what it needs. Give at most 7 items.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

### comment  `-- note`

Ignored; for people reading the PQL.

- ASCII: `-- note`
- Example: `SUM(@a) -- short version`

<details><summary>The prompt it compiles to</summary>

```text
Task: summarize.
Step:
1. Summarize (SUM): [on the file `a`] Summarize it: the main points only.
Output: plain prose. Return only the output, with no preamble.
```

</details>

### next statement  `; or new line`

Starts a new statement.

- ASCII: `;`
- Example: `$a := SUM(@a); $b := SUM(@b)`

<details><summary>The prompt it compiles to</summary>

```text
Task 1: summarize.
Step:
1. Summarize (SUM): [on the file `a`] Summarize it: the main points only.
Output: plain prose. Return only the output, with no preamble.
Call this result R1; later tasks refer to it by that name.

Task 2: summarize.
Step:
1. Summarize (SUM): [on the file `b`] Summarize it: the main points only.
Output: plain prose. Return only the output, with no preamble.
Call this result R2; later tasks refer to it by that name.
```

</details>

<a id="verbs"></a>
## 2. Verbs, by category

Write a verb as its code (`REV`) or its word (`review`), any case. Inputs: `@file`, `"text"`, `$name`, `_`. With no inputs, the first verb takes the input given after the prompt and later verbs take the result before them.

<a id="cat-analysis"></a>
### analysis

Look at something and report on it. Nothing gets changed.

| Code | Word | Output | Does |
|---|---|---|---|
| [`REV`](#verb-rev) | review | list | Review it critically and list concrete problems. For each: where it is, what is wrong, why it matters. |
| [`CRIT`](#verb-crit) | critique | list | Critique it: its strongest and weakest points, with reasons. |
| [`AUD`](#verb-aud) | audit | table | Audit it against the given criteria, item by item: pass or fail, with evidence. |
| [`DIAG`](#verb-diag) | diagnose | list | Diagnose the problem: the symptoms, the likely causes ranked by likelihood, and how to confirm each. |
| [`WHY`](#verb-why) | root-cause | num | Find the root cause by asking why repeatedly (five whys) until the cause can't be broken down further. |
| [`CMP`](#verb-cmp) | compare | table | Compare the inputs point by point: what is the same, what differs, and which is better for what. |
| [`EVAL`](#verb-eval) | evaluate | score | Evaluate how good it is. |
| [`RISK`](#verb-risk) | risks | table | List its risks: what could go wrong, how likely, how bad, and how to prevent it. |
| [`ASM`](#verb-asm) | assumptions | list | List the assumptions it makes, stated or hidden, and whether each holds. |
| [`GAP`](#verb-gap) | gaps | list | Find what is missing: cases, steps, parts or facts it needs but lacks. |
| [`FACT`](#verb-fact) | fact-check | table | Fact-check each claim in it: true, false or unverifiable, with the reason. |
| [`CLS`](#verb-cls) | classify | table | Classify each item into a category. |
| [`EXTR`](#verb-extr) | extract | list | Extract the requested items from it, exactly as they appear. |
| [`FIND`](#verb-find) | find | list | Find every place in it that matches what is asked, with its location. |
| [`CNT`](#verb-cnt) | count | text | Count the requested things in it and give the number. |
| [`PAT`](#verb-pat) | patterns | list | Find patterns, repeats and trends in it. |

<a id="verb-rev"></a>
#### `REV` · review

`REV(inputs)[modifiers] → list`

Review it critically and list concrete problems. For each: where it is, what is wrong, why it matters.

Example: `REV(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: review.
Step:
1. Review (REV): [on the file `notes.md`] Review it critically and list concrete problems. For each: where it is, what is wrong, why it matters.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-crit"></a>
#### `CRIT` · critique

`CRIT(inputs)[modifiers] → list`

Critique it: its strongest and weakest points, with reasons.

Example: `CRIT(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: critique.
Step:
1. Critique (CRIT): [on the file `notes.md`] Critique it: its strongest and weakest points, with reasons.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-aud"></a>
#### `AUD` · audit

`AUD(inputs)[modifiers] → table`

Audit it against the given criteria, item by item: pass or fail, with evidence.

Example: `AUD(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: audit.
Step:
1. Audit (AUD): [on the file `notes.md`] Audit it against the given criteria, item by item: pass or fail, with evidence.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-diag"></a>
#### `DIAG` · diagnose

`DIAG(inputs)[modifiers] → list`

Diagnose the problem: the symptoms, the likely causes ranked by likelihood, and how to confirm each.

Example: `DIAG(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: diagnose.
Step:
1. Diagnose (DIAG): [on the file `notes.md`] Diagnose the problem: the symptoms, the likely causes ranked by likelihood, and how to confirm each.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-why"></a>
#### `WHY` · root-cause

`WHY(inputs)[modifiers] → num`

Find the root cause by asking why repeatedly (five whys) until the cause can't be broken down further.

Example: `WHY(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: root-cause.
Step:
1. Root-cause (WHY): [on the file `notes.md`] Find the root cause by asking why repeatedly (five whys) until the cause can't be broken down further.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-cmp"></a>
#### `CMP` · compare

`CMP(inputs)[modifiers] → table`

Compare the inputs point by point: what is the same, what differs, and which is better for what.

Example: `CMP(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: compare.
Step:
1. Compare (CMP): [on the file `notes.md`] Compare the inputs point by point: what is the same, what differs, and which is better for what.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-eval"></a>
#### `EVAL` · evaluate

`EVAL(inputs)[modifiers] → score`

Evaluate how good it is.

Example: `EVAL(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: evaluate.
Step:
1. Evaluate (EVAL): [on the file `notes.md`] Evaluate how good it is.
Output: a number from 0 to 10 on the first line, then one line saying why. Return only the output, with no preamble.
```

</details>

<a id="verb-risk"></a>
#### `RISK` · risks

`RISK(inputs)[modifiers] → table`

List its risks: what could go wrong, how likely, how bad, and how to prevent it.

Example: `RISK(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: risks.
Step:
1. Risks (RISK): [on the file `notes.md`] List its risks: what could go wrong, how likely, how bad, and how to prevent it.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-asm"></a>
#### `ASM` · assumptions

`ASM(inputs)[modifiers] → list`

List the assumptions it makes, stated or hidden, and whether each holds.

Example: `ASM(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: assumptions.
Step:
1. Assumptions (ASM): [on the file `notes.md`] List the assumptions it makes, stated or hidden, and whether each holds.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-gap"></a>
#### `GAP` · gaps

`GAP(inputs)[modifiers] → list`

Find what is missing: cases, steps, parts or facts it needs but lacks.

Example: `GAP(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: gaps.
Step:
1. Gaps (GAP): [on the file `notes.md`] Find what is missing: cases, steps, parts or facts it needs but lacks.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-fact"></a>
#### `FACT` · fact-check

`FACT(inputs)[modifiers] → table`

Fact-check each claim in it: true, false or unverifiable, with the reason.

Example: `FACT(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: fact-check.
Step:
1. Fact-check (FACT): [on the file `notes.md`] Fact-check each claim in it: true, false or unverifiable, with the reason.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-cls"></a>
#### `CLS` · classify

`CLS(inputs)[modifiers] → table`

Classify each item into a category.

Example: `CLS(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: classify.
Step:
1. Classify (CLS): [on the file `notes.md`] Classify each item into a category.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-extr"></a>
#### `EXTR` · extract

`EXTR(inputs)[modifiers] → list`

Extract the requested items from it, exactly as they appear.

Example: `EXTR(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: extract.
Step:
1. Extract (EXTR): [on the file `notes.md`] Extract the requested items from it, exactly as they appear.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-find"></a>
#### `FIND` · find

`FIND(inputs)[modifiers] → list`

Find every place in it that matches what is asked, with its location.

Example: `FIND(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: find.
Step:
1. Find (FIND): [on the file `notes.md`] Find every place in it that matches what is asked, with its location.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-cnt"></a>
#### `CNT` · count

`CNT(inputs)[modifiers] → text`

Count the requested things in it and give the number.

Example: `CNT(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: count.
Step:
1. Count (CNT): [on the file `notes.md`] Count the requested things in it and give the number.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-pat"></a>
#### `PAT` · patterns

`PAT(inputs)[modifiers] → list`

Find patterns, repeats and trends in it.

Example: `PAT(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: patterns.
Step:
1. Patterns (PAT): [on the file `notes.md`] Find patterns, repeats and trends in it.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="cat-transform"></a>
### transform

Turn the input into a changed version of itself.

| Code | Word | Output | Does |
|---|---|---|---|
| [`SIMP`](#verb-simp) | simplify | text | Simplify it: same meaning, fewer and plainer words, nothing important lost. |
| [`SUM`](#verb-sum) | summarize | text | Summarize it: the main points only. |
| [`EXPL`](#verb-expl) | explain | text | Explain it so the audience understands what it is, how it works and why. |
| [`REWR`](#verb-rewr) | rewrite | text | Rewrite it in the requested way, keeping its meaning. |
| [`TRANS`](#verb-trans) | translate | text | Translate it into the requested language, keeping meaning and tone. |
| [`CONV`](#verb-conv) | convert | text | Convert it from one form to another (format, language, units, notation). |
| [`CUT`](#verb-cut) | shorten | text | Shorten it by removing what is least needed, wording kept where possible. |
| [`EXPD`](#verb-expd) | expand | text | Expand it with more detail, steps and examples. |
| [`ORG`](#verb-org) | organize | md | Reorganize it into a clear, logical order with headings, nothing added or lost. |
| [`MRG`](#verb-mrg) | merge | text | Merge the inputs into one, removing repeats and keeping every distinct point. |
| [`DCMP`](#verb-dcmp) | decompose | tree | Break it down into its parts, and those into smaller parts, until each part is simple. |
| [`ABS`](#verb-abs) | abstract | text | Abstract it: strip the specifics and state the general pattern or principle underneath. |
| [`FIX`](#verb-fix) | fix | text | Fix the errors in it and change nothing else. Then list each fix in one line. |
| [`REFAC`](#verb-refac) | refactor | code | Refactor the code: same behavior, cleaner structure. |
| [`FMT`](#verb-fmt) | format | text | Reformat it into the requested layout without changing its content. |
| [`OUTL`](#verb-outl) | outline | tree | Turn it into an outline of its structure. |
| [`SYNTH`](#verb-synth) | synthesize | text | Synthesize the inputs into one new idea that none of them states alone. |

<a id="verb-simp"></a>
#### `SIMP` · simplify

`SIMP(inputs)[modifiers] → text`

Simplify it: same meaning, fewer and plainer words, nothing important lost.

Example: `SIMP(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: simplify.
Step:
1. Simplify (SIMP): [on the file `notes.md`] Simplify it: same meaning, fewer and plainer words, nothing important lost.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-sum"></a>
#### `SUM` · summarize

`SUM(inputs)[modifiers] → text`

Summarize it: the main points only.

Example: `SUM(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: summarize.
Step:
1. Summarize (SUM): [on the file `notes.md`] Summarize it: the main points only.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-expl"></a>
#### `EXPL` · explain

`EXPL(inputs)[modifiers] → text`

Explain it so the audience understands what it is, how it works and why.

Example: `EXPL(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: explain.
Step:
1. Explain (EXPL): [on the file `notes.md`] Explain it so the audience understands what it is, how it works and why.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-rewr"></a>
#### `REWR` · rewrite

`REWR(inputs)[modifiers] → text`

Rewrite it in the requested way, keeping its meaning.

Example: `REWR(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: rewrite.
Step:
1. Rewrite (REWR): [on the file `notes.md`] Rewrite it in the requested way, keeping its meaning.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-trans"></a>
#### `TRANS` · translate

`TRANS(inputs)[modifiers] → text`

Translate it into the requested language, keeping meaning and tone.

Example: `TRANS(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: translate.
Step:
1. Translate (TRANS): [on the file `notes.md`] Translate it into the requested language, keeping meaning and tone.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-conv"></a>
#### `CONV` · convert

`CONV(inputs)[modifiers] → text`

Convert it from one form to another (format, language, units, notation).

Example: `CONV(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: convert.
Step:
1. Convert (CONV): [on the file `notes.md`] Convert it from one form to another (format, language, units, notation).
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-cut"></a>
#### `CUT` · shorten

`CUT(inputs)[modifiers] → text`

Shorten it by removing what is least needed, wording kept where possible.

Example: `CUT(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: shorten.
Step:
1. Shorten (CUT): [on the file `notes.md`] Shorten it by removing what is least needed, wording kept where possible.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-expd"></a>
#### `EXPD` · expand

`EXPD(inputs)[modifiers] → text`

Expand it with more detail, steps and examples.

Example: `EXPD(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: expand.
Step:
1. Expand (EXPD): [on the file `notes.md`] Expand it with more detail, steps and examples.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-org"></a>
#### `ORG` · organize

`ORG(inputs)[modifiers] → md`

Reorganize it into a clear, logical order with headings, nothing added or lost.

Example: `ORG(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: organize.
Step:
1. Organize (ORG): [on the file `notes.md`] Reorganize it into a clear, logical order with headings, nothing added or lost.
Output: a markdown document with headings. Return only the output, with no preamble.
```

</details>

<a id="verb-mrg"></a>
#### `MRG` · merge

`MRG(inputs)[modifiers] → text`

Merge the inputs into one, removing repeats and keeping every distinct point.

Example: `MRG(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: merge.
Step:
1. Merge (MRG): [on the file `notes.md`] Merge the inputs into one, removing repeats and keeping every distinct point.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-dcmp"></a>
#### `DCMP` · decompose

`DCMP(inputs)[modifiers] → tree`

Break it down into its parts, and those into smaller parts, until each part is simple.

Example: `DCMP(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: decompose.
Step:
1. Decompose (DCMP): [on the file `notes.md`] Break it down into its parts, and those into smaller parts, until each part is simple.
Output: an indented outline, parents above their children. Return only the output, with no preamble.
```

</details>

<a id="verb-abs"></a>
#### `ABS` · abstract

`ABS(inputs)[modifiers] → text`

Abstract it: strip the specifics and state the general pattern or principle underneath.

Example: `ABS(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: abstract.
Step:
1. Abstract (ABS): [on the file `notes.md`] Abstract it: strip the specifics and state the general pattern or principle underneath.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-fix"></a>
#### `FIX` · fix

`FIX(inputs)[modifiers] → text`

Fix the errors in it and change nothing else. Then list each fix in one line.

Example: `FIX(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: fix.
Step:
1. Fix (FIX): [on the file `notes.md`] Fix the errors in it and change nothing else. Then list each fix in one line.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-refac"></a>
#### `REFAC` · refactor

`REFAC(inputs)[modifiers] → code`

Refactor the code: same behavior, cleaner structure.

Example: `REFAC(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: refactor.
Step:
1. Refactor (REFAC): [on the file `notes.md`] Refactor the code: same behavior, cleaner structure.
Output: code only, in one fenced code block. Return only the output, with no preamble.
```

</details>

<a id="verb-fmt"></a>
#### `FMT` · format

`FMT(inputs)[modifiers] → text`

Reformat it into the requested layout without changing its content.

Example: `FMT(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: format.
Step:
1. Format (FMT): [on the file `notes.md`] Reformat it into the requested layout without changing its content.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-outl"></a>
#### `OUTL` · outline

`OUTL(inputs)[modifiers] → tree`

Turn it into an outline of its structure.

Example: `OUTL(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: outline.
Step:
1. Outline (OUTL): [on the file `notes.md`] Turn it into an outline of its structure.
Output: an indented outline, parents above their children. Return only the output, with no preamble.
```

</details>

<a id="verb-synth"></a>
#### `SYNTH` · synthesize

`SYNTH(inputs)[modifiers] → text`

Synthesize the inputs into one new idea that none of them states alone.

Example: `SYNTH(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: synthesize.
Step:
1. Synthesize (SYNTH): [on the file `notes.md`] Synthesize the inputs into one new idea that none of them states alone.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="cat-generate"></a>
### generate

Make something new from the input.

| Code | Word | Output | Does |
|---|---|---|---|
| [`GEN`](#verb-gen) | generate | text | Create what is asked for, meeting every constraint. |
| [`IDEA`](#verb-idea) | brainstorm | list | Brainstorm distinct ideas for it, varied, not small variations of one. |
| [`PLAN`](#verb-plan) | plan | num | Make a step-by-step plan to do it: each step concrete, in order, with what it needs. |
| [`ANS`](#verb-ans) | answer | text | Answer the question directly first, then support it. |
| [`QS`](#verb-qs) | questions | list | Write the questions that most need answering about it. |
| [`EX`](#verb-ex) | examples | list | Give concrete examples of it. |
| [`TEST`](#verb-test) | tests | code | Write tests for it: normal cases, edge cases and failure cases. |
| [`DOC`](#verb-doc) | document | md | Write documentation for it: what it is, how to use it, inputs, outputs, examples. |
| [`NAME`](#verb-name) | name | list | Suggest names for it that are short, clear and fit what it does. |
| [`ANLG`](#verb-anlg) | analogy | list | Find how nature or existing systems solve the same problem, and what carries over. |
| [`ALT`](#verb-alt) | alternatives | list | Give alternative ways to do it, each with its main trade-off. |
| [`CODE`](#verb-code) | implement | code | Write working code that does it. |

<a id="verb-gen"></a>
#### `GEN` · generate

`GEN(inputs)[modifiers] → text`

Create what is asked for, meeting every constraint.

Example: `GEN(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: generate.
Step:
1. Generate (GEN): [on the file `notes.md`] Create what is asked for, meeting every constraint.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-idea"></a>
#### `IDEA` · brainstorm

`IDEA(inputs)[modifiers] → list`

Brainstorm distinct ideas for it, varied, not small variations of one.

Example: `IDEA(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: brainstorm.
Step:
1. Brainstorm (IDEA): [on the file `notes.md`] Brainstorm distinct ideas for it, varied, not small variations of one.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-plan"></a>
#### `PLAN` · plan

`PLAN(inputs)[modifiers] → num`

Make a step-by-step plan to do it: each step concrete, in order, with what it needs.

Example: `PLAN(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: plan.
Step:
1. Plan (PLAN): [on the file `notes.md`] Make a step-by-step plan to do it: each step concrete, in order, with what it needs.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-ans"></a>
#### `ANS` · answer

`ANS(inputs)[modifiers] → text`

Answer the question directly first, then support it.

Example: `ANS(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: answer.
Step:
1. Answer (ANS): [on the file `notes.md`] Answer the question directly first, then support it.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-qs"></a>
#### `QS` · questions

`QS(inputs)[modifiers] → list`

Write the questions that most need answering about it.

Example: `QS(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: questions.
Step:
1. Questions (QS): [on the file `notes.md`] Write the questions that most need answering about it.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-ex"></a>
#### `EX` · examples

`EX(inputs)[modifiers] → list`

Give concrete examples of it.

Example: `EX(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: examples.
Step:
1. Examples (EX): [on the file `notes.md`] Give concrete examples of it.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-test"></a>
#### `TEST` · tests

`TEST(inputs)[modifiers] → code`

Write tests for it: normal cases, edge cases and failure cases.

Example: `TEST(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: tests.
Step:
1. Tests (TEST): [on the file `notes.md`] Write tests for it: normal cases, edge cases and failure cases.
Output: code only, in one fenced code block. Return only the output, with no preamble.
```

</details>

<a id="verb-doc"></a>
#### `DOC` · document

`DOC(inputs)[modifiers] → md`

Write documentation for it: what it is, how to use it, inputs, outputs, examples.

Example: `DOC(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: document.
Step:
1. Document (DOC): [on the file `notes.md`] Write documentation for it: what it is, how to use it, inputs, outputs, examples.
Output: a markdown document with headings. Return only the output, with no preamble.
```

</details>

<a id="verb-name"></a>
#### `NAME` · name

`NAME(inputs)[modifiers] → list`

Suggest names for it that are short, clear and fit what it does.

Example: `NAME(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: name.
Step:
1. Name (NAME): [on the file `notes.md`] Suggest names for it that are short, clear and fit what it does.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-anlg"></a>
#### `ANLG` · analogy

`ANLG(inputs)[modifiers] → list`

Find how nature or existing systems solve the same problem, and what carries over.

Example: `ANLG(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: analogy.
Step:
1. Analogy (ANLG): [on the file `notes.md`] Find how nature or existing systems solve the same problem, and what carries over.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-alt"></a>
#### `ALT` · alternatives

`ALT(inputs)[modifiers] → list`

Give alternative ways to do it, each with its main trade-off.

Example: `ALT(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: alternatives.
Step:
1. Alternatives (ALT): [on the file `notes.md`] Give alternative ways to do it, each with its main trade-off.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-code"></a>
#### `CODE` · implement

`CODE(inputs)[modifiers] → code`

Write working code that does it.

Example: `CODE(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: implement.
Step:
1. Implement (CODE): [on the file `notes.md`] Write working code that does it.
Output: code only, in one fenced code block. Return only the output, with no preamble.
```

</details>

<a id="cat-decide"></a>
### decide

Choose, rank or judge between options.

| Code | Word | Output | Does |
|---|---|---|---|
| [`PICK`](#verb-pick) | choose | text | Choose the single best option and say why it beats the others. |
| [`RANK`](#verb-rank) | rank | num | Rank the options from best to worst, with a reason for each place. |
| [`PRIO`](#verb-prio) | prioritize | num | Order the items by what should be done first: impact against effort. |
| [`REC`](#verb-rec) | recommend | text | Give one recommendation and the reason. No survey of options. |
| [`DEC`](#verb-dec) | decide | yn | Decide yes or no. |
| [`TRADE`](#verb-trade) | trade-offs | table | Lay out the trade-offs: what each choice gains and what it costs. |
| [`STEEL`](#verb-steel) | steelman | text | Give the strongest, fairest version of the other side's argument. |

<a id="verb-pick"></a>
#### `PICK` · choose

`PICK(inputs)[modifiers] → text`

Choose the single best option and say why it beats the others.

Example: `PICK(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: choose.
Step:
1. Choose (PICK): [on the file `notes.md`] Choose the single best option and say why it beats the others.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-rank"></a>
#### `RANK` · rank

`RANK(inputs)[modifiers] → num`

Rank the options from best to worst, with a reason for each place.

Example: `RANK(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: rank.
Step:
1. Rank (RANK): [on the file `notes.md`] Rank the options from best to worst, with a reason for each place.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-prio"></a>
#### `PRIO` · prioritize

`PRIO(inputs)[modifiers] → num`

Order the items by what should be done first: impact against effort.

Example: `PRIO(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: prioritize.
Step:
1. Prioritize (PRIO): [on the file `notes.md`] Order the items by what should be done first: impact against effort.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-rec"></a>
#### `REC` · recommend

`REC(inputs)[modifiers] → text`

Give one recommendation and the reason. No survey of options.

Example: `REC(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: recommend.
Step:
1. Recommend (REC): [on the file `notes.md`] Give one recommendation and the reason. No survey of options.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-dec"></a>
#### `DEC` · decide

`DEC(inputs)[modifiers] → yn`

Decide yes or no.

Example: `DEC(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: decide.
Step:
1. Decide (DEC): [on the file `notes.md`] Decide yes or no.
Output: the word yes or no on the first line, then one line saying why. Return only the output, with no preamble.
```

</details>

<a id="verb-trade"></a>
#### `TRADE` · trade-offs

`TRADE(inputs)[modifiers] → table`

Lay out the trade-offs: what each choice gains and what it costs.

Example: `TRADE(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: trade-offs.
Step:
1. Trade-offs (TRADE): [on the file `notes.md`] Lay out the trade-offs: what each choice gains and what it costs.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-steel"></a>
#### `STEEL` · steelman

`STEEL(inputs)[modifiers] → text`

Give the strongest, fairest version of the other side's argument.

Example: `STEEL(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: steelman.
Step:
1. Steelman (STEEL): [on the file `notes.md`] Give the strongest, fairest version of the other side's argument.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="cat-logic"></a>
### logic

Check, prove, define or bound something.

| Code | Word | Output | Does |
|---|---|---|---|
| [`CHK`](#verb-chk) | check | yn | Check whether it meets the condition. |
| [`PROVE`](#verb-prove) | prove | num | Prove or disprove it step by step; every step follows from the ones before. |
| [`CONS`](#verb-cons) | consistency | list | Find where it contradicts itself or the given source. |
| [`VALID`](#verb-valid) | validate | list | Validate it against its rules or schema and list every violation. |
| [`BOUND`](#verb-bound) | bound | text | Find a provable limit: what can't be done here, or the best that is possible, and why. |
| [`DEF`](#verb-def) | define | text | Define it precisely: what it is, what it is not, and one example. |
| [`EST`](#verb-est) | estimate | text | Estimate it, showing the numbers used and the range of error. |
| [`CEX`](#verb-cex) | counterexample | list | Find counterexamples: concrete cases where the claim fails. |
| [`VERIF`](#verb-verif) | verify | table | Verify each claim by checking it directly (run it, test it, look it up) and say how each was checked. |

<a id="verb-chk"></a>
#### `CHK` · check

`CHK(inputs)[modifiers] → yn`

Check whether it meets the condition.

Example: `CHK(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: check.
Step:
1. Check (CHK): [on the file `notes.md`] Check whether it meets the condition.
Output: the word yes or no on the first line, then one line saying why. Return only the output, with no preamble.
```

</details>

<a id="verb-prove"></a>
#### `PROVE` · prove

`PROVE(inputs)[modifiers] → num`

Prove or disprove it step by step; every step follows from the ones before.

Example: `PROVE(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: prove.
Step:
1. Prove (PROVE): [on the file `notes.md`] Prove or disprove it step by step; every step follows from the ones before.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-cons"></a>
#### `CONS` · consistency

`CONS(inputs)[modifiers] → list`

Find where it contradicts itself or the given source.

Example: `CONS(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: consistency.
Step:
1. Consistency (CONS): [on the file `notes.md`] Find where it contradicts itself or the given source.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-valid"></a>
#### `VALID` · validate

`VALID(inputs)[modifiers] → list`

Validate it against its rules or schema and list every violation.

Example: `VALID(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: validate.
Step:
1. Validate (VALID): [on the file `notes.md`] Validate it against its rules or schema and list every violation.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-bound"></a>
#### `BOUND` · bound

`BOUND(inputs)[modifiers] → text`

Find a provable limit: what can't be done here, or the best that is possible, and why.

Example: `BOUND(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: bound.
Step:
1. Bound (BOUND): [on the file `notes.md`] Find a provable limit: what can't be done here, or the best that is possible, and why.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-def"></a>
#### `DEF` · define

`DEF(inputs)[modifiers] → text`

Define it precisely: what it is, what it is not, and one example.

Example: `DEF(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: define.
Step:
1. Define (DEF): [on the file `notes.md`] Define it precisely: what it is, what it is not, and one example.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-est"></a>
#### `EST` · estimate

`EST(inputs)[modifiers] → text`

Estimate it, showing the numbers used and the range of error.

Example: `EST(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: estimate.
Step:
1. Estimate (EST): [on the file `notes.md`] Estimate it, showing the numbers used and the range of error.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-cex"></a>
#### `CEX` · counterexample

`CEX(inputs)[modifiers] → list`

Find counterexamples: concrete cases where the claim fails.

Example: `CEX(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: counterexample.
Step:
1. Counterexample (CEX): [on the file `notes.md`] Find counterexamples: concrete cases where the claim fails.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-verif"></a>
#### `VERIF` · verify

`VERIF(inputs)[modifiers] → table`

Verify each claim by checking it directly (run it, test it, look it up) and say how each was checked.

Example: `VERIF(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: verify.
Step:
1. Verify (VERIF): [on the file `notes.md`] Verify each claim by checking it directly (run it, test it, look it up) and say how each was checked.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="cat-meta"></a>
### meta

Steer how the work is done: context, role, reasoning, questions.

| Code | Word | Output | Does |
|---|---|---|---|
| [`CTX`](#verb-ctx) | context | (steers the steps after it) | Take this as background for the steps that follow; do not act on it by itself. |
| [`ROLE`](#verb-role) | act as | (steers the steps after it) | Act as the given role for the steps that follow. |
| [`STEP`](#verb-step) | reason | num | Work through it step by step, showing each step. |
| [`ASK`](#verb-ask) | clarify | list | Before doing anything, ask the questions needed to do it right, and stop. |
| [`CONF`](#verb-conf) | confidence | text | Say how confident you are in it (0-100%) and what would change that. |

<a id="verb-ctx"></a>
#### `CTX` · context

`CTX(inputs)[modifiers]`

Take this as background for the steps that follow; do not act on it by itself.

Example: `CTX(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: context.
Step:
1. Context (CTX): [on the file `notes.md`] Take this as background for the steps that follow; do not act on it by itself.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-role"></a>
#### `ROLE` · act as

`ROLE(inputs)[modifiers]`

Act as the given role for the steps that follow.

Example: `ROLE(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: act as.
Step:
1. Act as (ROLE): [on the file `notes.md`] Act as the given role for the steps that follow.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-step"></a>
#### `STEP` · reason

`STEP(inputs)[modifiers] → num`

Work through it step by step, showing each step.

Example: `STEP(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: reason.
Step:
1. Reason (STEP): [on the file `notes.md`] Work through it step by step, showing each step.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-ask"></a>
#### `ASK` · clarify

`ASK(inputs)[modifiers] → list`

Before doing anything, ask the questions needed to do it right, and stop.

Example: `ASK(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: clarify.
Step:
1. Clarify (ASK): [on the file `notes.md`] Before doing anything, ask the questions needed to do it right, and stop.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-conf"></a>
#### `CONF` · confidence

`CONF(inputs)[modifiers] → text`

Say how confident you are in it (0-100%) and what would change that.

Example: `CONF(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: confidence.
Step:
1. Confidence (CONF): [on the file `notes.md`] Say how confident you are in it (0-100%) and what would change that.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="cat-learn"></a>
### learn

Teach, practise and remember: lessons, quizzes, flashcards, roadmaps.

| Code | Word | Output | Does |
|---|---|---|---|
| [`TEACH`](#verb-teach) | teach | md | Teach it as a lesson, from what the learner already knows up to mastery: the idea, an example, practice, then a check. |
| [`QUIZ`](#verb-quiz) | quiz | num | Write quiz questions that test real understanding, not recall; put all the answers after all the questions. |
| [`FLASH`](#verb-flash) | flashcards | cards | Turn it into flashcards: one fact or idea per card, a short cue on the front and the answer on the back. |
| [`SRS`](#verb-srs) | spaced-repetition | table | Make a spaced-repetition schedule for it: what to review on which day, with gaps that grow as recall gets stronger. |
| [`ROAD`](#verb-road) | roadmap | num | Lay out a roadmap from zero to mastery: the stages in order, what each covers, and how to know each is done. |
| [`DEEP`](#verb-deep) | go-deeper | md | Go one level deeper than the input: the mechanisms, edge cases and finer distinctions underneath it. |
| [`MNEM`](#verb-mnem) | mnemonic | list | Make memory aids for it: mnemonics, acronyms, images or stories that make it stick. |
| [`MMAP`](#verb-mmap) | mind-map | tree | Turn it into a mind map: the central idea, its main branches, and the ideas off each branch. |
| [`GLOS`](#verb-glos) | glossary | table | Make a glossary of its terms: each term with a plain one-line meaning. |
| [`DRILL`](#verb-drill) | drill | num | Write practice drills for it, from easy to hard, each with its answer. |
| [`FEYN`](#verb-feyn) | feynman | text | Explain it as if teaching a beginner, then point out where the explanation gets vague: those are the gaps to study. |
| [`LEVEL`](#verb-level) | assess-level | text | Work out the learner's level from what they wrote: what they know, what they don't yet, and what to learn next. |

<a id="verb-teach"></a>
#### `TEACH` · teach

`TEACH(inputs)[modifiers] → md`

Teach it as a lesson, from what the learner already knows up to mastery: the idea, an example, practice, then a check.

Example: `TEACH(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: teach.
Step:
1. Teach (TEACH): [on the file `notes.md`] Teach it as a lesson, from what the learner already knows up to mastery: the idea, an example, practice, then a check.
Output: a markdown document with headings. Return only the output, with no preamble.
```

</details>

<a id="verb-quiz"></a>
#### `QUIZ` · quiz

`QUIZ(inputs)[modifiers] → num`

Write quiz questions that test real understanding, not recall; put all the answers after all the questions.

Example: `QUIZ(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: quiz.
Step:
1. Quiz (QUIZ): [on the file `notes.md`] Write quiz questions that test real understanding, not recall; put all the answers after all the questions.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-flash"></a>
#### `FLASH` · flashcards

`FLASH(inputs)[modifiers] → cards`

Turn it into flashcards: one fact or idea per card, a short cue on the front and the answer on the back.

Example: `FLASH(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: flashcards.
Step:
1. Flashcards (FLASH): [on the file `notes.md`] Turn it into flashcards: one fact or idea per card, a short cue on the front and the answer on the back.
Output: flashcards, one per line as: front | back. Return only the output, with no preamble.
```

</details>

<a id="verb-srs"></a>
#### `SRS` · spaced-repetition

`SRS(inputs)[modifiers] → table`

Make a spaced-repetition schedule for it: what to review on which day, with gaps that grow as recall gets stronger.

Example: `SRS(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: spaced-repetition.
Step:
1. Spaced-repetition (SRS): [on the file `notes.md`] Make a spaced-repetition schedule for it: what to review on which day, with gaps that grow as recall gets stronger.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-road"></a>
#### `ROAD` · roadmap

`ROAD(inputs)[modifiers] → num`

Lay out a roadmap from zero to mastery: the stages in order, what each covers, and how to know each is done.

Example: `ROAD(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: roadmap.
Step:
1. Roadmap (ROAD): [on the file `notes.md`] Lay out a roadmap from zero to mastery: the stages in order, what each covers, and how to know each is done.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-deep"></a>
#### `DEEP` · go-deeper

`DEEP(inputs)[modifiers] → md`

Go one level deeper than the input: the mechanisms, edge cases and finer distinctions underneath it.

Example: `DEEP(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: go-deeper.
Step:
1. Go-deeper (DEEP): [on the file `notes.md`] Go one level deeper than the input: the mechanisms, edge cases and finer distinctions underneath it.
Output: a markdown document with headings. Return only the output, with no preamble.
```

</details>

<a id="verb-mnem"></a>
#### `MNEM` · mnemonic

`MNEM(inputs)[modifiers] → list`

Make memory aids for it: mnemonics, acronyms, images or stories that make it stick.

Example: `MNEM(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: mnemonic.
Step:
1. Mnemonic (MNEM): [on the file `notes.md`] Make memory aids for it: mnemonics, acronyms, images or stories that make it stick.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-mmap"></a>
#### `MMAP` · mind-map

`MMAP(inputs)[modifiers] → tree`

Turn it into a mind map: the central idea, its main branches, and the ideas off each branch.

Example: `MMAP(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: mind-map.
Step:
1. Mind-map (MMAP): [on the file `notes.md`] Turn it into a mind map: the central idea, its main branches, and the ideas off each branch.
Output: an indented outline, parents above their children. Return only the output, with no preamble.
```

</details>

<a id="verb-glos"></a>
#### `GLOS` · glossary

`GLOS(inputs)[modifiers] → table`

Make a glossary of its terms: each term with a plain one-line meaning.

Example: `GLOS(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: glossary.
Step:
1. Glossary (GLOS): [on the file `notes.md`] Make a glossary of its terms: each term with a plain one-line meaning.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-drill"></a>
#### `DRILL` · drill

`DRILL(inputs)[modifiers] → num`

Write practice drills for it, from easy to hard, each with its answer.

Example: `DRILL(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: drill.
Step:
1. Drill (DRILL): [on the file `notes.md`] Write practice drills for it, from easy to hard, each with its answer.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-feyn"></a>
#### `FEYN` · feynman

`FEYN(inputs)[modifiers] → text`

Explain it as if teaching a beginner, then point out where the explanation gets vague: those are the gaps to study.

Example: `FEYN(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: feynman.
Step:
1. Feynman (FEYN): [on the file `notes.md`] Explain it as if teaching a beginner, then point out where the explanation gets vague: those are the gaps to study.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-level"></a>
#### `LEVEL` · assess-level

`LEVEL(inputs)[modifiers] → text`

Work out the learner's level from what they wrote: what they know, what they don't yet, and what to learn next.

Example: `LEVEL(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: assess-level.
Step:
1. Assess-level (LEVEL): [on the file `notes.md`] Work out the learner's level from what they wrote: what they know, what they don't yet, and what to learn next.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="cat-math"></a>
### math

Mathematics: solve, derive, model, count, prove the pieces (algebra, combinatorics, probability, group and game theory).

| Code | Word | Output | Does |
|---|---|---|---|
| [`SOLVE`](#verb-solve) | solve | text | Solve it, showing each step, then check the answer by putting it back in. |
| [`FORMAL`](#verb-formal) | formalize | text | Write it in formal notation: define every symbol, then state it as equations, logic or sets. |
| [`DERIV`](#verb-deriv) | derive | num | Derive the result from first principles, one justified step at a time. |
| [`CALC`](#verb-calc) | calculate | text | Calculate the exact value, showing the working and the units. |
| [`OPT`](#verb-opt) | optimize | text | Find the best choice under the constraints: state the objective, the constraints, the optimum, and why it is optimal. |
| [`MODEL`](#verb-model) | model | md | Build a mathematical model of it: the variables, how they relate, the assumptions, and what the model predicts. |
| [`ENUM`](#verb-enum) | enumerate | list | List every possibility systematically (cases, permutations, combinations), with none missed and none repeated. |
| [`WAYS`](#verb-ways) | count-ways | text | Count the ways it can happen (permutations, combinations, arrangements), showing the formula and the number. |
| [`PROB`](#verb-prob) | probability | text | Work out the probability, stating the model and every assumption. |
| [`STAT`](#verb-stat) | statistics | table | Describe it statistically: centre, spread, shape and outliers, and which differences are real and which are noise. |
| [`SYM`](#verb-sym) | symmetry | list | Find its symmetries and invariants: what stays the same under which changes (the group theory view). |
| [`FRAC`](#verb-frac) | fractal | text | Find self-similar structure in it: the pattern that repeats at different scales, and the rule that generates it. |
| [`GAME`](#verb-game) | game-theory | table | Analyse it as a game: the players, their moves and payoffs, the equilibria, and the best strategy. |
| [`GRAPH`](#verb-graph) | graph | list | Model it as a graph: the nodes, the edges and what they mean, then what the shape shows (paths, hubs, cycles). |
| [`DIM`](#verb-dim) | dimensions | text | Check units and dimensions: every quantity's units, and whether each equation balances. |
| [`EQUIV`](#verb-equiv) | equivalent | yn | Decide whether the inputs are equivalent: prove it, or give a counterexample. |

<a id="verb-solve"></a>
#### `SOLVE` · solve

`SOLVE(inputs)[modifiers] → text`

Solve it, showing each step, then check the answer by putting it back in.

Example: `SOLVE(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: solve.
Step:
1. Solve (SOLVE): [on the file `notes.md`] Solve it, showing each step, then check the answer by putting it back in.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-formal"></a>
#### `FORMAL` · formalize

`FORMAL(inputs)[modifiers] → text`

Write it in formal notation: define every symbol, then state it as equations, logic or sets.

Example: `FORMAL(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: formalize.
Step:
1. Formalize (FORMAL): [on the file `notes.md`] Write it in formal notation: define every symbol, then state it as equations, logic or sets.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-deriv"></a>
#### `DERIV` · derive

`DERIV(inputs)[modifiers] → num`

Derive the result from first principles, one justified step at a time.

Example: `DERIV(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: derive.
Step:
1. Derive (DERIV): [on the file `notes.md`] Derive the result from first principles, one justified step at a time.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-calc"></a>
#### `CALC` · calculate

`CALC(inputs)[modifiers] → text`

Calculate the exact value, showing the working and the units.

Example: `CALC(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: calculate.
Step:
1. Calculate (CALC): [on the file `notes.md`] Calculate the exact value, showing the working and the units.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-opt"></a>
#### `OPT` · optimize

`OPT(inputs)[modifiers] → text`

Find the best choice under the constraints: state the objective, the constraints, the optimum, and why it is optimal.

Example: `OPT(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: optimize.
Step:
1. Optimize (OPT): [on the file `notes.md`] Find the best choice under the constraints: state the objective, the constraints, the optimum, and why it is optimal.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-model"></a>
#### `MODEL` · model

`MODEL(inputs)[modifiers] → md`

Build a mathematical model of it: the variables, how they relate, the assumptions, and what the model predicts.

Example: `MODEL(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: model.
Step:
1. Model (MODEL): [on the file `notes.md`] Build a mathematical model of it: the variables, how they relate, the assumptions, and what the model predicts.
Output: a markdown document with headings. Return only the output, with no preamble.
```

</details>

<a id="verb-enum"></a>
#### `ENUM` · enumerate

`ENUM(inputs)[modifiers] → list`

List every possibility systematically (cases, permutations, combinations), with none missed and none repeated.

Example: `ENUM(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: enumerate.
Step:
1. Enumerate (ENUM): [on the file `notes.md`] List every possibility systematically (cases, permutations, combinations), with none missed and none repeated.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-ways"></a>
#### `WAYS` · count-ways

`WAYS(inputs)[modifiers] → text`

Count the ways it can happen (permutations, combinations, arrangements), showing the formula and the number.

Example: `WAYS(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: count-ways.
Step:
1. Count-ways (WAYS): [on the file `notes.md`] Count the ways it can happen (permutations, combinations, arrangements), showing the formula and the number.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-prob"></a>
#### `PROB` · probability

`PROB(inputs)[modifiers] → text`

Work out the probability, stating the model and every assumption.

Example: `PROB(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: probability.
Step:
1. Probability (PROB): [on the file `notes.md`] Work out the probability, stating the model and every assumption.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-stat"></a>
#### `STAT` · statistics

`STAT(inputs)[modifiers] → table`

Describe it statistically: centre, spread, shape and outliers, and which differences are real and which are noise.

Example: `STAT(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: statistics.
Step:
1. Statistics (STAT): [on the file `notes.md`] Describe it statistically: centre, spread, shape and outliers, and which differences are real and which are noise.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-sym"></a>
#### `SYM` · symmetry

`SYM(inputs)[modifiers] → list`

Find its symmetries and invariants: what stays the same under which changes (the group theory view).

Example: `SYM(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: symmetry.
Step:
1. Symmetry (SYM): [on the file `notes.md`] Find its symmetries and invariants: what stays the same under which changes (the group theory view).
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-frac"></a>
#### `FRAC` · fractal

`FRAC(inputs)[modifiers] → text`

Find self-similar structure in it: the pattern that repeats at different scales, and the rule that generates it.

Example: `FRAC(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: fractal.
Step:
1. Fractal (FRAC): [on the file `notes.md`] Find self-similar structure in it: the pattern that repeats at different scales, and the rule that generates it.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-game"></a>
#### `GAME` · game-theory

`GAME(inputs)[modifiers] → table`

Analyse it as a game: the players, their moves and payoffs, the equilibria, and the best strategy.

Example: `GAME(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: game-theory.
Step:
1. Game-theory (GAME): [on the file `notes.md`] Analyse it as a game: the players, their moves and payoffs, the equilibria, and the best strategy.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-graph"></a>
#### `GRAPH` · graph

`GRAPH(inputs)[modifiers] → list`

Model it as a graph: the nodes, the edges and what they mean, then what the shape shows (paths, hubs, cycles).

Example: `GRAPH(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: graph.
Step:
1. Graph (GRAPH): [on the file `notes.md`] Model it as a graph: the nodes, the edges and what they mean, then what the shape shows (paths, hubs, cycles).
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-dim"></a>
#### `DIM` · dimensions

`DIM(inputs)[modifiers] → text`

Check units and dimensions: every quantity's units, and whether each equation balances.

Example: `DIM(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: dimensions.
Step:
1. Dimensions (DIM): [on the file `notes.md`] Check units and dimensions: every quantity's units, and whether each equation balances.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-equiv"></a>
#### `EQUIV` · equivalent

`EQUIV(inputs)[modifiers] → yn`

Decide whether the inputs are equivalent: prove it, or give a counterexample.

Example: `EQUIV(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: equivalent.
Step:
1. Equivalent (EQUIV): [on the file `notes.md`] Decide whether the inputs are equivalent: prove it, or give a counterexample.
Output: the word yes or no on the first line, then one line saying why. Return only the output, with no preamble.
```

</details>

<a id="cat-compute"></a>
### compute

Computation and data: sort, filter, group, join, parse, simulate, trace, encode, and compare by meaning.

| Code | Word | Output | Does |
|---|---|---|---|
| [`SORT`](#verb-sort) | sort | list | Sort the items by the given key, and say which order was used. |
| [`FILT`](#verb-filt) | filter | list | Keep only the items that meet the condition, and say how many were dropped. |
| [`GRP`](#verb-grp) | group | md | Group the items by the given key, with a heading and a count for each group. |
| [`DEDUP`](#verb-dedup) | dedupe | list | Remove duplicates and near-duplicates, keeping the best version of each. |
| [`JOIN`](#verb-join) | join | table | Join the inputs on their shared key into one table, and list the rows that didn't match. |
| [`PARSE`](#verb-parse) | parse | json | Parse it into structured data with clear field names. |
| [`SCHEMA`](#verb-schema) | schema | code | Infer its schema: every field, its type, whether it can be missing, and an example value. |
| [`QUERY`](#verb-query) | query | table | Answer the query over the data, showing the rows that matter. |
| [`DIFF`](#verb-diff) | diff | diff | Show exactly what changed between the inputs, and nothing else. |
| [`NORM`](#verb-norm) | normalize | text | Normalize it to one consistent form: spelling, units, formats and names. |
| [`TAG`](#verb-tag) | tag | table | Tag each item with short labels for what it is about. |
| [`SIM`](#verb-sim) | similarity | table | Score how similar each pair of items is (0 to 1) and say what makes them alike or different. |
| [`CLUS`](#verb-clus) | cluster | md | Cluster the items into natural groups, name each group, and say what holds it together. |
| [`VEC`](#verb-vec) | vectorize | json | Describe each item as a vector of named features scored 0 to 1, the same features for every item, so items can be compared by number. (A model-made feature vector, not a trained embedding.) |
| [`NEAR`](#verb-near) | nearest | list | Find the items nearest in meaning to the target, ranked, with why each is close. |
| [`REDU`](#verb-redu) | reduce | text | Combine all the items into one result (a total, a consensus or a synthesis), showing how. |
| [`SAMP`](#verb-samp) | sample | list | Pick a representative sample of the items and say how it was chosen. |
| [`SIMU`](#verb-simu) | simulate | num | Simulate it step by step: the state at each step, and where it ends up. |
| [`TRACE`](#verb-trace) | trace | num | Trace its execution or flow by hand: each step, the values at that step, and the result. |
| [`BIGO`](#verb-bigo) | complexity | text | Work out its time and space complexity (Big-O), with the reason. |
| [`ALGO`](#verb-algo) | algorithm | num | Design an algorithm for it: the steps, why it is correct, and what it costs. |
| [`ENCD`](#verb-encd) | encode | text | Encode it in the requested scheme (cipher, encoding, compression), and say how to decode it. |
| [`DECD`](#verb-decd) | decode | text | Decode it, and say which scheme it was in. |
| [`INDEX`](#verb-index) | index | table | Build an index of it: every key term with where it appears. |

<a id="verb-sort"></a>
#### `SORT` · sort

`SORT(inputs)[modifiers] → list`

Sort the items by the given key, and say which order was used.

Example: `SORT(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: sort.
Step:
1. Sort (SORT): [on the file `notes.md`] Sort the items by the given key, and say which order was used.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-filt"></a>
#### `FILT` · filter

`FILT(inputs)[modifiers] → list`

Keep only the items that meet the condition, and say how many were dropped.

Example: `FILT(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: filter.
Step:
1. Filter (FILT): [on the file `notes.md`] Keep only the items that meet the condition, and say how many were dropped.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-grp"></a>
#### `GRP` · group

`GRP(inputs)[modifiers] → md`

Group the items by the given key, with a heading and a count for each group.

Example: `GRP(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: group.
Step:
1. Group (GRP): [on the file `notes.md`] Group the items by the given key, with a heading and a count for each group.
Output: a markdown document with headings. Return only the output, with no preamble.
```

</details>

<a id="verb-dedup"></a>
#### `DEDUP` · dedupe

`DEDUP(inputs)[modifiers] → list`

Remove duplicates and near-duplicates, keeping the best version of each.

Example: `DEDUP(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: dedupe.
Step:
1. Dedupe (DEDUP): [on the file `notes.md`] Remove duplicates and near-duplicates, keeping the best version of each.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-join"></a>
#### `JOIN` · join

`JOIN(inputs)[modifiers] → table`

Join the inputs on their shared key into one table, and list the rows that didn't match.

Example: `JOIN(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: join.
Step:
1. Join (JOIN): [on the file `notes.md`] Join the inputs on their shared key into one table, and list the rows that didn't match.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-parse"></a>
#### `PARSE` · parse

`PARSE(inputs)[modifiers] → json`

Parse it into structured data with clear field names.

Example: `PARSE(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: parse.
Step:
1. Parse (PARSE): [on the file `notes.md`] Parse it into structured data with clear field names.
Output: valid JSON only, no other text. Return only the output, with no preamble.
```

</details>

<a id="verb-schema"></a>
#### `SCHEMA` · schema

`SCHEMA(inputs)[modifiers] → code`

Infer its schema: every field, its type, whether it can be missing, and an example value.

Example: `SCHEMA(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: schema.
Step:
1. Schema (SCHEMA): [on the file `notes.md`] Infer its schema: every field, its type, whether it can be missing, and an example value.
Output: code only, in one fenced code block. Return only the output, with no preamble.
```

</details>

<a id="verb-query"></a>
#### `QUERY` · query

`QUERY(inputs)[modifiers] → table`

Answer the query over the data, showing the rows that matter.

Example: `QUERY(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: query.
Step:
1. Query (QUERY): [on the file `notes.md`] Answer the query over the data, showing the rows that matter.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-diff"></a>
#### `DIFF` · diff

`DIFF(inputs)[modifiers] → diff`

Show exactly what changed between the inputs, and nothing else.

Example: `DIFF(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: diff.
Step:
1. Diff (DIFF): [on the file `notes.md`] Show exactly what changed between the inputs, and nothing else.
Output: a unified diff of the changes only. Return only the output, with no preamble.
```

</details>

<a id="verb-norm"></a>
#### `NORM` · normalize

`NORM(inputs)[modifiers] → text`

Normalize it to one consistent form: spelling, units, formats and names.

Example: `NORM(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: normalize.
Step:
1. Normalize (NORM): [on the file `notes.md`] Normalize it to one consistent form: spelling, units, formats and names.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-tag"></a>
#### `TAG` · tag

`TAG(inputs)[modifiers] → table`

Tag each item with short labels for what it is about.

Example: `TAG(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: tag.
Step:
1. Tag (TAG): [on the file `notes.md`] Tag each item with short labels for what it is about.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-sim"></a>
#### `SIM` · similarity

`SIM(inputs)[modifiers] → table`

Score how similar each pair of items is (0 to 1) and say what makes them alike or different.

Example: `SIM(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: similarity.
Step:
1. Similarity (SIM): [on the file `notes.md`] Score how similar each pair of items is (0 to 1) and say what makes them alike or different.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-clus"></a>
#### `CLUS` · cluster

`CLUS(inputs)[modifiers] → md`

Cluster the items into natural groups, name each group, and say what holds it together.

Example: `CLUS(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: cluster.
Step:
1. Cluster (CLUS): [on the file `notes.md`] Cluster the items into natural groups, name each group, and say what holds it together.
Output: a markdown document with headings. Return only the output, with no preamble.
```

</details>

<a id="verb-vec"></a>
#### `VEC` · vectorize

`VEC(inputs)[modifiers] → json`

Describe each item as a vector of named features scored 0 to 1, the same features for every item, so items can be compared by number. (A model-made feature vector, not a trained embedding.)

Example: `VEC(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: vectorize.
Step:
1. Vectorize (VEC): [on the file `notes.md`] Describe each item as a vector of named features scored 0 to 1, the same features for every item, so items can be compared by number. (A model-made feature vector, not a trained embedding.)
Output: valid JSON only, no other text. Return only the output, with no preamble.
```

</details>

<a id="verb-near"></a>
#### `NEAR` · nearest

`NEAR(inputs)[modifiers] → list`

Find the items nearest in meaning to the target, ranked, with why each is close.

Example: `NEAR(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: nearest.
Step:
1. Nearest (NEAR): [on the file `notes.md`] Find the items nearest in meaning to the target, ranked, with why each is close.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-redu"></a>
#### `REDU` · reduce

`REDU(inputs)[modifiers] → text`

Combine all the items into one result (a total, a consensus or a synthesis), showing how.

Example: `REDU(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: reduce.
Step:
1. Reduce (REDU): [on the file `notes.md`] Combine all the items into one result (a total, a consensus or a synthesis), showing how.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-samp"></a>
#### `SAMP` · sample

`SAMP(inputs)[modifiers] → list`

Pick a representative sample of the items and say how it was chosen.

Example: `SAMP(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: sample.
Step:
1. Sample (SAMP): [on the file `notes.md`] Pick a representative sample of the items and say how it was chosen.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-simu"></a>
#### `SIMU` · simulate

`SIMU(inputs)[modifiers] → num`

Simulate it step by step: the state at each step, and where it ends up.

Example: `SIMU(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: simulate.
Step:
1. Simulate (SIMU): [on the file `notes.md`] Simulate it step by step: the state at each step, and where it ends up.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-trace"></a>
#### `TRACE` · trace

`TRACE(inputs)[modifiers] → num`

Trace its execution or flow by hand: each step, the values at that step, and the result.

Example: `TRACE(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: trace.
Step:
1. Trace (TRACE): [on the file `notes.md`] Trace its execution or flow by hand: each step, the values at that step, and the result.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-bigo"></a>
#### `BIGO` · complexity

`BIGO(inputs)[modifiers] → text`

Work out its time and space complexity (Big-O), with the reason.

Example: `BIGO(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: complexity.
Step:
1. Complexity (BIGO): [on the file `notes.md`] Work out its time and space complexity (Big-O), with the reason.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-algo"></a>
#### `ALGO` · algorithm

`ALGO(inputs)[modifiers] → num`

Design an algorithm for it: the steps, why it is correct, and what it costs.

Example: `ALGO(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: algorithm.
Step:
1. Algorithm (ALGO): [on the file `notes.md`] Design an algorithm for it: the steps, why it is correct, and what it costs.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-encd"></a>
#### `ENCD` · encode

`ENCD(inputs)[modifiers] → text`

Encode it in the requested scheme (cipher, encoding, compression), and say how to decode it.

Example: `ENCD(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: encode.
Step:
1. Encode (ENCD): [on the file `notes.md`] Encode it in the requested scheme (cipher, encoding, compression), and say how to decode it.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-decd"></a>
#### `DECD` · decode

`DECD(inputs)[modifiers] → text`

Decode it, and say which scheme it was in.

Example: `DECD(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: decode.
Step:
1. Decode (DECD): [on the file `notes.md`] Decode it, and say which scheme it was in.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-index"></a>
#### `INDEX` · index

`INDEX(inputs)[modifiers] → table`

Build an index of it: every key term with where it appears.

Example: `INDEX(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: index.
Step:
1. Index (INDEX): [on the file `notes.md`] Build an index of it: every key term with where it appears.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="cat-research"></a>
### research

Research methods: hypotheses, experiments, ablations, baselines, literature, honest status.

| Code | Word | Output | Does |
|---|---|---|---|
| [`HYP`](#verb-hyp) | hypothesis | list | State falsifiable hypotheses about it, each with the result that would prove it wrong. |
| [`EXP`](#verb-exp) | experiment | md | Design an experiment to test it: question, hypothesis, variables, metrics, baselines, ablations, seeds and the pass bar. |
| [`ABL`](#verb-abl) | ablate | table | Plan ablations: remove or change one part at a time and say what each would tell you. |
| [`BASE`](#verb-base) | baselines | list | Name the baselines it must beat, including the simplest one, and why each matters. |
| [`LIT`](#verb-lit) | literature | table | Review what is known about it: the key works, what each found, and where they disagree. |
| [`SOTA`](#verb-sota) | state-of-the-art | table | Summarize the state of the art: the best current methods, their results and their limits. |
| [`OPEN`](#verb-open) | open-problems | list | List the open problems: what nobody has solved yet, and why each is hard. |
| [`ATTK`](#verb-attk) | attack | num | Attack the open problem: decompose it, try known methods, look for a provable boundary, then a workaround, and say honestly how far it got. |
| [`STATUS`](#verb-status) | honest-status | table | Label each part with its honest status, SOLVED, PARTIAL, WORKAROUND, WIP or OPEN, with the evidence for the label. |
| [`REPRO`](#verb-repro) | reproduce | num | Check it can be reproduced: what is needed, the exact steps, and what could make results differ. |
| [`THREAT`](#verb-threat) | threats | list | List the threats to validity: confounds, leaks, small samples, and anything else that could make the result wrong. |
| [`METR`](#verb-metr) | metrics | table | Pick the metrics that show whether it works: how to measure each, and what counts as good. |
| [`PEER`](#verb-peer) | peer-review | list | Peer-review it as a tough reviewer: the claims, the evidence, the weaknesses, and a verdict. |
| [`PAPER`](#verb-paper) | write-up | md | Write it up as a paper: title, claim, method, evidence, related work, limitations and honest status. |

<a id="verb-hyp"></a>
#### `HYP` · hypothesis

`HYP(inputs)[modifiers] → list`

State falsifiable hypotheses about it, each with the result that would prove it wrong.

Example: `HYP(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: hypothesis.
Step:
1. Hypothesis (HYP): [on the file `notes.md`] State falsifiable hypotheses about it, each with the result that would prove it wrong.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-exp"></a>
#### `EXP` · experiment

`EXP(inputs)[modifiers] → md`

Design an experiment to test it: question, hypothesis, variables, metrics, baselines, ablations, seeds and the pass bar.

Example: `EXP(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: experiment.
Step:
1. Experiment (EXP): [on the file `notes.md`] Design an experiment to test it: question, hypothesis, variables, metrics, baselines, ablations, seeds and the pass bar.
Output: a markdown document with headings. Return only the output, with no preamble.
```

</details>

<a id="verb-abl"></a>
#### `ABL` · ablate

`ABL(inputs)[modifiers] → table`

Plan ablations: remove or change one part at a time and say what each would tell you.

Example: `ABL(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: ablate.
Step:
1. Ablate (ABL): [on the file `notes.md`] Plan ablations: remove or change one part at a time and say what each would tell you.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-base"></a>
#### `BASE` · baselines

`BASE(inputs)[modifiers] → list`

Name the baselines it must beat, including the simplest one, and why each matters.

Example: `BASE(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: baselines.
Step:
1. Baselines (BASE): [on the file `notes.md`] Name the baselines it must beat, including the simplest one, and why each matters.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-lit"></a>
#### `LIT` · literature

`LIT(inputs)[modifiers] → table`

Review what is known about it: the key works, what each found, and where they disagree.

Example: `LIT(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: literature.
Step:
1. Literature (LIT): [on the file `notes.md`] Review what is known about it: the key works, what each found, and where they disagree.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-sota"></a>
#### `SOTA` · state-of-the-art

`SOTA(inputs)[modifiers] → table`

Summarize the state of the art: the best current methods, their results and their limits.

Example: `SOTA(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: state-of-the-art.
Step:
1. State-of-the-art (SOTA): [on the file `notes.md`] Summarize the state of the art: the best current methods, their results and their limits.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-open"></a>
#### `OPEN` · open-problems

`OPEN(inputs)[modifiers] → list`

List the open problems: what nobody has solved yet, and why each is hard.

Example: `OPEN(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: open-problems.
Step:
1. Open-problems (OPEN): [on the file `notes.md`] List the open problems: what nobody has solved yet, and why each is hard.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-attk"></a>
#### `ATTK` · attack

`ATTK(inputs)[modifiers] → num`

Attack the open problem: decompose it, try known methods, look for a provable boundary, then a workaround, and say honestly how far it got.

Example: `ATTK(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: attack.
Step:
1. Attack (ATTK): [on the file `notes.md`] Attack the open problem: decompose it, try known methods, look for a provable boundary, then a workaround, and say honestly how far it got.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-status"></a>
#### `STATUS` · honest-status

`STATUS(inputs)[modifiers] → table`

Label each part with its honest status, SOLVED, PARTIAL, WORKAROUND, WIP or OPEN, with the evidence for the label.

Example: `STATUS(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: honest-status.
Step:
1. Honest-status (STATUS): [on the file `notes.md`] Label each part with its honest status, SOLVED, PARTIAL, WORKAROUND, WIP or OPEN, with the evidence for the label.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-repro"></a>
#### `REPRO` · reproduce

`REPRO(inputs)[modifiers] → num`

Check it can be reproduced: what is needed, the exact steps, and what could make results differ.

Example: `REPRO(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: reproduce.
Step:
1. Reproduce (REPRO): [on the file `notes.md`] Check it can be reproduced: what is needed, the exact steps, and what could make results differ.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-threat"></a>
#### `THREAT` · threats

`THREAT(inputs)[modifiers] → list`

List the threats to validity: confounds, leaks, small samples, and anything else that could make the result wrong.

Example: `THREAT(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: threats.
Step:
1. Threats (THREAT): [on the file `notes.md`] List the threats to validity: confounds, leaks, small samples, and anything else that could make the result wrong.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-metr"></a>
#### `METR` · metrics

`METR(inputs)[modifiers] → table`

Pick the metrics that show whether it works: how to measure each, and what counts as good.

Example: `METR(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: metrics.
Step:
1. Metrics (METR): [on the file `notes.md`] Pick the metrics that show whether it works: how to measure each, and what counts as good.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-peer"></a>
#### `PEER` · peer-review

`PEER(inputs)[modifiers] → list`

Peer-review it as a tough reviewer: the claims, the evidence, the weaknesses, and a verdict.

Example: `PEER(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: peer-review.
Step:
1. Peer-review (PEER): [on the file `notes.md`] Peer-review it as a tough reviewer: the claims, the evidence, the weaknesses, and a verdict.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-paper"></a>
#### `PAPER` · write-up

`PAPER(inputs)[modifiers] → md`

Write it up as a paper: title, claim, method, evidence, related work, limitations and honest status.

Example: `PAPER(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: write-up.
Step:
1. Write-up (PAPER): [on the file `notes.md`] Write it up as a paper: title, claim, method, evidence, related work, limitations and honest status.
Output: a markdown document with headings. Return only the output, with no preamble.
```

</details>

<a id="cat-build"></a>
### build

Design and engineering: specs, architecture, prototypes, pipelines, interfaces, naming standards, debugging.

| Code | Word | Output | Does |
|---|---|---|---|
| [`SPEC`](#verb-spec) | spec | md | Write a spec for it: purpose, inputs, outputs, constraints, and how to know it is done. |
| [`ARCH`](#verb-arch) | architecture | md | Design its architecture: the parts, how information flows between them, and why it is shaped that way. |
| [`PROTO`](#verb-proto) | prototype | code | Build the smallest working prototype that proves the idea. |
| [`PIPE`](#verb-pipe) | pipeline | num | Lay it out as a pipeline: the stages in order, what passes between them, and the checks between stages. |
| [`API`](#verb-api) | interface | code | Design its interface: the functions or endpoints, their inputs, outputs and errors. |
| [`STD`](#verb-std) | standardize | table | Standardize its names and terms: one naming rule, applied to every item, with old and new names side by side. |
| [`ACRO`](#verb-acro) | acronyms | table | Make short, unique, searchable acronyms or codes for the items, with what each stands for. |
| [`SCALE`](#verb-scale) | scale | list | Say what breaks as it grows 10x, 100x and 1000x, and how to fix each. |
| [`DEBUG`](#verb-debug) | debug | num | Debug it: reproduce the problem, narrow it down, find the cause, fix it, and check the fix. |
| [`PERF`](#verb-perf) | speed-up | list | Find what makes it slow and how to make it faster, biggest win first. |
| [`SEC`](#verb-sec) | security-review | table | Check its security: what can be attacked, how, how badly, and the fix. |
| [`UX`](#verb-ux) | usability | list | Review it from the user's side: where they get confused or stuck, and how to fix each. |
| [`MOCK`](#verb-mock) | mock-up | md | Sketch a mock-up of it: the layout, the parts, and what each part does. |
| [`DIAGRAM`](#verb-diagram) | diagram | mermaid | Draw it as a diagram (flowchart, sequence or structure), labelled so it reads on its own. |

<a id="verb-spec"></a>
#### `SPEC` · spec

`SPEC(inputs)[modifiers] → md`

Write a spec for it: purpose, inputs, outputs, constraints, and how to know it is done.

Example: `SPEC(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: spec.
Step:
1. Spec (SPEC): [on the file `notes.md`] Write a spec for it: purpose, inputs, outputs, constraints, and how to know it is done.
Output: a markdown document with headings. Return only the output, with no preamble.
```

</details>

<a id="verb-arch"></a>
#### `ARCH` · architecture

`ARCH(inputs)[modifiers] → md`

Design its architecture: the parts, how information flows between them, and why it is shaped that way.

Example: `ARCH(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: architecture.
Step:
1. Architecture (ARCH): [on the file `notes.md`] Design its architecture: the parts, how information flows between them, and why it is shaped that way.
Output: a markdown document with headings. Return only the output, with no preamble.
```

</details>

<a id="verb-proto"></a>
#### `PROTO` · prototype

`PROTO(inputs)[modifiers] → code`

Build the smallest working prototype that proves the idea.

Example: `PROTO(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: prototype.
Step:
1. Prototype (PROTO): [on the file `notes.md`] Build the smallest working prototype that proves the idea.
Output: code only, in one fenced code block. Return only the output, with no preamble.
```

</details>

<a id="verb-pipe"></a>
#### `PIPE` · pipeline

`PIPE(inputs)[modifiers] → num`

Lay it out as a pipeline: the stages in order, what passes between them, and the checks between stages.

Example: `PIPE(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: pipeline.
Step:
1. Pipeline (PIPE): [on the file `notes.md`] Lay it out as a pipeline: the stages in order, what passes between them, and the checks between stages.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-api"></a>
#### `API` · interface

`API(inputs)[modifiers] → code`

Design its interface: the functions or endpoints, their inputs, outputs and errors.

Example: `API(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: interface.
Step:
1. Interface (API): [on the file `notes.md`] Design its interface: the functions or endpoints, their inputs, outputs and errors.
Output: code only, in one fenced code block. Return only the output, with no preamble.
```

</details>

<a id="verb-std"></a>
#### `STD` · standardize

`STD(inputs)[modifiers] → table`

Standardize its names and terms: one naming rule, applied to every item, with old and new names side by side.

Example: `STD(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: standardize.
Step:
1. Standardize (STD): [on the file `notes.md`] Standardize its names and terms: one naming rule, applied to every item, with old and new names side by side.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-acro"></a>
#### `ACRO` · acronyms

`ACRO(inputs)[modifiers] → table`

Make short, unique, searchable acronyms or codes for the items, with what each stands for.

Example: `ACRO(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: acronyms.
Step:
1. Acronyms (ACRO): [on the file `notes.md`] Make short, unique, searchable acronyms or codes for the items, with what each stands for.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-scale"></a>
#### `SCALE` · scale

`SCALE(inputs)[modifiers] → list`

Say what breaks as it grows 10x, 100x and 1000x, and how to fix each.

Example: `SCALE(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: scale.
Step:
1. Scale (SCALE): [on the file `notes.md`] Say what breaks as it grows 10x, 100x and 1000x, and how to fix each.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-debug"></a>
#### `DEBUG` · debug

`DEBUG(inputs)[modifiers] → num`

Debug it: reproduce the problem, narrow it down, find the cause, fix it, and check the fix.

Example: `DEBUG(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: debug.
Step:
1. Debug (DEBUG): [on the file `notes.md`] Debug it: reproduce the problem, narrow it down, find the cause, fix it, and check the fix.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-perf"></a>
#### `PERF` · speed-up

`PERF(inputs)[modifiers] → list`

Find what makes it slow and how to make it faster, biggest win first.

Example: `PERF(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: speed-up.
Step:
1. Speed-up (PERF): [on the file `notes.md`] Find what makes it slow and how to make it faster, biggest win first.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-sec"></a>
#### `SEC` · security-review

`SEC(inputs)[modifiers] → table`

Check its security: what can be attacked, how, how badly, and the fix.

Example: `SEC(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: security-review.
Step:
1. Security-review (SEC): [on the file `notes.md`] Check its security: what can be attacked, how, how badly, and the fix.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-ux"></a>
#### `UX` · usability

`UX(inputs)[modifiers] → list`

Review it from the user's side: where they get confused or stuck, and how to fix each.

Example: `UX(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: usability.
Step:
1. Usability (UX): [on the file `notes.md`] Review it from the user's side: where they get confused or stuck, and how to fix each.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-mock"></a>
#### `MOCK` · mock-up

`MOCK(inputs)[modifiers] → md`

Sketch a mock-up of it: the layout, the parts, and what each part does.

Example: `MOCK(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: mock-up.
Step:
1. Mock-up (MOCK): [on the file `notes.md`] Sketch a mock-up of it: the layout, the parts, and what each part does.
Output: a markdown document with headings. Return only the output, with no preamble.
```

</details>

<a id="verb-diagram"></a>
#### `DIAGRAM` · diagram

`DIAGRAM(inputs)[modifiers] → mermaid`

Draw it as a diagram (flowchart, sequence or structure), labelled so it reads on its own.

Example: `DIAGRAM(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: diagram.
Step:
1. Diagram (DIAGRAM): [on the file `notes.md`] Draw it as a diagram (flowchart, sequence or structure), labelled so it reads on its own.
Output: a Mermaid diagram in one fenced code block. Return only the output, with no preamble.
```

</details>

<a id="cat-solve"></a>
### solve

A problem-solving rubric: first principles, does it need this, does it have to be this way, mutate, workaround.

| Code | Word | Output | Does |
|---|---|---|---|
| [`FIRST`](#verb-first) | first-principles | num | Rebuild it from first principles: the basic truths, and what follows from them, ignoring how it is usually done. |
| [`NEED`](#verb-need) | need-check | table | For each part ask: does it actually need this? Keep, cut or simplify each one, with why. |
| [`MUST`](#verb-must) | must-check | table | For each part ask: does it have to be this way? Give the alternative wherever it doesn't. |
| [`MUT`](#verb-mut) | mutate | list | Make variations of it: change one thing at a time (swap, invert, scale, combine, remove) and say what each changes. |
| [`WORK`](#verb-work) | workaround | list | Find workarounds where no full solution exists; label each WORKAROUND and say what it costs. |
| [`INVT`](#verb-invt) | invert | list | Turn it around: work backwards from the goal, or ask how to cause the opposite and then avoid that. |
| [`PREM`](#verb-prem) | pre-mortem | list | Imagine it has already failed: list the most likely reasons, and how to prevent each. |
| [`SCOPE`](#verb-scope) | scope | list | Set the scope: what is in, what is out, and why. |
| [`DRIFT`](#verb-drift) | direction-check | list | Check the work is still aimed at the goal: what advances it, what is a side track, and what to stop. |

<a id="verb-first"></a>
#### `FIRST` · first-principles

`FIRST(inputs)[modifiers] → num`

Rebuild it from first principles: the basic truths, and what follows from them, ignoring how it is usually done.

Example: `FIRST(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: first-principles.
Step:
1. First-principles (FIRST): [on the file `notes.md`] Rebuild it from first principles: the basic truths, and what follows from them, ignoring how it is usually done.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-need"></a>
#### `NEED` · need-check

`NEED(inputs)[modifiers] → table`

For each part ask: does it actually need this? Keep, cut or simplify each one, with why.

Example: `NEED(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: need-check.
Step:
1. Need-check (NEED): [on the file `notes.md`] For each part ask: does it actually need this? Keep, cut or simplify each one, with why.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-must"></a>
#### `MUST` · must-check

`MUST(inputs)[modifiers] → table`

For each part ask: does it have to be this way? Give the alternative wherever it doesn't.

Example: `MUST(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: must-check.
Step:
1. Must-check (MUST): [on the file `notes.md`] For each part ask: does it have to be this way? Give the alternative wherever it doesn't.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

<a id="verb-mut"></a>
#### `MUT` · mutate

`MUT(inputs)[modifiers] → list`

Make variations of it: change one thing at a time (swap, invert, scale, combine, remove) and say what each changes.

Example: `MUT(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: mutate.
Step:
1. Mutate (MUT): [on the file `notes.md`] Make variations of it: change one thing at a time (swap, invert, scale, combine, remove) and say what each changes.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-work"></a>
#### `WORK` · workaround

`WORK(inputs)[modifiers] → list`

Find workarounds where no full solution exists; label each WORKAROUND and say what it costs.

Example: `WORK(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: workaround.
Step:
1. Workaround (WORK): [on the file `notes.md`] Find workarounds where no full solution exists; label each WORKAROUND and say what it costs.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-invt"></a>
#### `INVT` · invert

`INVT(inputs)[modifiers] → list`

Turn it around: work backwards from the goal, or ask how to cause the opposite and then avoid that.

Example: `INVT(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: invert.
Step:
1. Invert (INVT): [on the file `notes.md`] Turn it around: work backwards from the goal, or ask how to cause the opposite and then avoid that.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-prem"></a>
#### `PREM` · pre-mortem

`PREM(inputs)[modifiers] → list`

Imagine it has already failed: list the most likely reasons, and how to prevent each.

Example: `PREM(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: pre-mortem.
Step:
1. Pre-mortem (PREM): [on the file `notes.md`] Imagine it has already failed: list the most likely reasons, and how to prevent each.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-scope"></a>
#### `SCOPE` · scope

`SCOPE(inputs)[modifiers] → list`

Set the scope: what is in, what is out, and why.

Example: `SCOPE(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: scope.
Step:
1. Scope (SCOPE): [on the file `notes.md`] Set the scope: what is in, what is out, and why.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="verb-drift"></a>
#### `DRIFT` · direction-check

`DRIFT(inputs)[modifiers] → list`

Check the work is still aimed at the goal: what advances it, what is a side track, and what to stop.

Example: `DRIFT(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: direction-check.
Step:
1. Direction-check (DRIFT): [on the file `notes.md`] Check the work is still aimed at the goal: what advances it, what is a side track, and what to stop.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

<a id="cat-govern"></a>
### govern

Standing rules for an AI assistant working for a person: ask first, log, back up, check the machine, tell them plainly. Used in rules (ID ⊢ ...) and anywhere else.

| Code | Word | Output | Does |
|---|---|---|---|
| [`DO`](#verb-do) | do | text | Do exactly what the instruction says, nothing more. |
| [`YES`](#verb-yes) | get-yes | text | Stop and get the user's plain yes to this exact thing, at this moment, before doing it. An edit to a draft is not a yes. |
| [`LOG`](#verb-log) | log | text | Log the action to the work log under your own name only: what, why, and where any backup is. |
| [`BACKUP`](#verb-backup) | back-up | text | Look at it first, say why the change is safe, and save a copy before changing, moving or deleting it. |
| [`SAVE`](#verb-save) | save-rule | text | Save the user's instruction as a rule (in the rules file and memory) with the date, their words and why. First cross-check older rules and raise any overlap or conflict. |
| [`WATCH`](#verb-watch) | watch | text | Attach a watcher to the long job and report the moment it ends, done or failed. |
| [`LIVE`](#verb-live) | live-check | text | Read the machine's state right now (free RAM, heat, what's running) before deciding anything that depends on it. Never reuse an old reading. |
| [`CLAIM`](#verb-claim) | claim | text | Claim the files on the shared claim board before editing them. If another agent holds them, wait or do other work. |
| [`OPENF`](#verb-openf) | open-for-user | text | Open the file for the user in their editor and say what it is and why they need it. |
| [`TELL`](#verb-tell) | tell | text | Tell the user plainly, in short words, what happened and what it means for them. No hedging, no jargon. |
| [`TESTUI`](#verb-testui) | click-test | text | Prove the build works with automated tests that click through the real thing, before handing it to the user. They are not the tester. |
| [`WRITE`](#verb-write) | write-file | text | Write the result to one file (name it with to=) as UTF-8, creating it or replacing only that file, then say the path and what is in it. Change no other file. |
| [`GIVEN`](#verb-given) | given | text | Take this as a known fact for the rest of the work. It is context, not a step: do nothing because of it alone, and don't re-check, question or ask about it. |
| [`GOAL`](#verb-goal) | goal | text | This is the aim the steps serve. Use it to choose between options and to judge when the work is done. It is not a step: don't start on it directly, and don't widen the work to reach all of it in one go. |
| [`SETTLE`](#verb-settle) | settle | text | Before you end, end or wait out every background task and process you started (ones started on purpose to outlive the run excepted) so none is still running. Monitor watchers and tail -f followers count: stop them too. Do not end the run on a background-task notice; the run ends only after its last step. |
| [`UPKEEP`](#verb-upkeep) | upkeep | text | Keep this current as the work goes: in the same turn anything it shows changes, update it, with honest status. It stays the one place this is kept, not a copy and not someone's head. Stale is wrong, so fix stale entries the moment you see them. |
| [`READ`](#verb-read) | read | text | Open and read this file (or source) in full now, before the next step, and work from what it says now, not from memory or an older copy of it. If it is missing or can't be read, say so; don't guess its contents. |
| [`BG`](#verb-bg) | background | text | This work runs too long for one run (about 10 min or more). Start it as a background process, named so it can be found later, writing its results to a file (name it with to=), then end the run without waiting on it. The next run reads that file first and never starts the same work again. |
| [`STOP`](#verb-stop) | stop | text | Stop here: don't go on with the work and start nothing new. Do only the steps this rule names after it, then end. Don't look for a way around the stop, and don't ask to go on unless the rule says to. |
| [`APPEND`](#verb-append) | append | text | Add this to the end of one file (name it with to=) as UTF-8, creating it if missing. Keep everything already in it: never rewrite, reorder or drop earlier lines. If focus= names a heading, add it under that heading. For a .json file, add it as one new entry at the end of the file's top-level list and keep the file valid JSON. Change no other file. |
| [`RAMP`](#verb-ramp) | ramp | text | Start with the smallest input that can show whether it works, and run one test at a time. Go to a bigger input only after the smaller one passes; if one fails, fix it at that size before going bigger. Don't start with the full-size run. |
| [`CHECKPOINT`](#verb-checkpoint) | checkpoint | text | Save partial results to a file as you go, after each piece that finishes, not only at the end, so a run that is cut off loses nothing. The next run reads that file first and picks up where it stopped instead of starting over. |
| [`UTF8`](#verb-utf8) | utf8 | text | Read and write every text file as UTF-8. Don't save through PowerShell's Set-Content, Out-File or > defaults: they write another encoding and turn emoji and symbols into junk. After each edit, check the file's emoji and special characters are intact and the code still parses (e.g. node --check for .js). |
| [`AREA`](#verb-area) | area | text | Work only inside this area (the files, folders and code it names). Everything outside it is someone else's finished work: read it if you need to, but don't change, move or delete it, not even through a script. If the job needs a change outside the area, stop and ask first, saying what and why. |
| [`NEXT`](#verb-next) | next | text | Take the next step from the plan it names: read that plan file in full now, find its first item that is not done by the plan's own status marks (if items have none, the item the focus names), and do that one item only. If it names several options, do the first concrete one; if it names only a goal, take the smallest step toward that goal and say which step and why. Don't take the step from memory, old notes or your own ideas, and don't start a second item in the same run. |
| [`ROOTFIX`](#verb-rootfix) | root-fix | text | Before fixing a failure, name what produces it and what else that cause hits. Fix that whole class with one rule; only if it is truly a one-off, fix just this case and say it is a one-off. Look for the members of the class nobody has tested yet and check them. Then say the fix level (this case, the class, or the cause) and what is left. |
| [`METHOD`](#verb-method) | by-method | text | Reason by a written method: name each step's kind of reasoning (deduce, induce, abduce, analogize, cause, plan) and run that kind's check. Check anything checkable by running it before calling it done. When stuck or the result disappoints, run the fixedness counters (generic parts, out of context, needed properties then search, past the first ideas, question the method) and keep searching before saying it can't be done. Keep chains short with a check after each step. Say your confidence and what you did not search. |

<a id="verb-do"></a>
#### `DO` · do

`DO(inputs)[modifiers] → text`

Do exactly what the instruction says, nothing more.

Example: `DO(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: do.
Step:
1. Do (DO): [on the file `notes.md`] Do exactly what the instruction says, nothing more.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-yes"></a>
#### `YES` · get-yes

`YES(inputs)[modifiers] → text`

Stop and get the user's plain yes to this exact thing, at this moment, before doing it. An edit to a draft is not a yes.

Example: `YES(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: get-yes.
Step:
1. Get-yes (YES): [on the file `notes.md`] Stop and get the user's plain yes to this exact thing, at this moment, before doing it. An edit to a draft is not a yes.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-log"></a>
#### `LOG` · log

`LOG(inputs)[modifiers] → text`

Log the action to the work log under your own name only: what, why, and where any backup is.

Example: `LOG(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: log.
Step:
1. Log (LOG): [on the file `notes.md`] Log the action to the work log under your own name only: what, why, and where any backup is.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-backup"></a>
#### `BACKUP` · back-up

`BACKUP(inputs)[modifiers] → text`

Look at it first, say why the change is safe, and save a copy before changing, moving or deleting it.

Example: `BACKUP(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: back-up.
Step:
1. Back-up (BACKUP): [on the file `notes.md`] Look at it first, say why the change is safe, and save a copy before changing, moving or deleting it.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-save"></a>
#### `SAVE` · save-rule

`SAVE(inputs)[modifiers] → text`

Save the user's instruction as a rule (in the rules file and memory) with the date, their words and why. First cross-check older rules and raise any overlap or conflict.

Example: `SAVE(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: save-rule.
Step:
1. Save-rule (SAVE): [on the file `notes.md`] Save the user's instruction as a rule (in the rules file and memory) with the date, their words and why. First cross-check older rules and raise any overlap or conflict.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-watch"></a>
#### `WATCH` · watch

`WATCH(inputs)[modifiers] → text`

Attach a watcher to the long job and report the moment it ends, done or failed.

Example: `WATCH(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: watch.
Step:
1. Watch (WATCH): [on the file `notes.md`] Attach a watcher to the long job and report the moment it ends, done or failed.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-live"></a>
#### `LIVE` · live-check

`LIVE(inputs)[modifiers] → text`

Read the machine's state right now (free RAM, heat, what's running) before deciding anything that depends on it. Never reuse an old reading.

Example: `LIVE(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: live-check.
Step:
1. Live-check (LIVE): [on the file `notes.md`] Read the machine's state right now (free RAM, heat, what's running) before deciding anything that depends on it. Never reuse an old reading.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-claim"></a>
#### `CLAIM` · claim

`CLAIM(inputs)[modifiers] → text`

Claim the files on the shared claim board before editing them. If another agent holds them, wait or do other work.

Example: `CLAIM(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: claim.
Step:
1. Claim (CLAIM): [on the file `notes.md`] Claim the files on the shared claim board before editing them. If another agent holds them, wait or do other work.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-openf"></a>
#### `OPENF` · open-for-user

`OPENF(inputs)[modifiers] → text`

Open the file for the user in their editor and say what it is and why they need it.

Example: `OPENF(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: open-for-user.
Step:
1. Open-for-user (OPENF): [on the file `notes.md`] Open the file for the user in their editor and say what it is and why they need it.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-tell"></a>
#### `TELL` · tell

`TELL(inputs)[modifiers] → text`

Tell the user plainly, in short words, what happened and what it means for them. No hedging, no jargon.

Example: `TELL(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: tell.
Step:
1. Tell (TELL): [on the file `notes.md`] Tell the user plainly, in short words, what happened and what it means for them. No hedging, no jargon.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-testui"></a>
#### `TESTUI` · click-test

`TESTUI(inputs)[modifiers] → text`

Prove the build works with automated tests that click through the real thing, before handing it to the user. They are not the tester.

Example: `TESTUI(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: click-test.
Step:
1. Click-test (TESTUI): [on the file `notes.md`] Prove the build works with automated tests that click through the real thing, before handing it to the user. They are not the tester.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-write"></a>
#### `WRITE` · write-file

`WRITE(inputs)[modifiers] → text`

Write the result to one file (name it with to=) as UTF-8, creating it or replacing only that file, then say the path and what is in it. Change no other file.

Example: `WRITE(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: write-file.
Step:
1. Write-file (WRITE): [on the file `notes.md`] Write the result to one file (name it with to=) as UTF-8, creating it or replacing only that file, then say the path and what is in it. Change no other file.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-given"></a>
#### `GIVEN` · given

`GIVEN(inputs)[modifiers] → text`

Take this as a known fact for the rest of the work. It is context, not a step: do nothing because of it alone, and don't re-check, question or ask about it.

Example: `GIVEN(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: given.
Step:
1. Given (GIVEN): [on the file `notes.md`] Take this as a known fact for the rest of the work. It is context, not a step: do nothing because of it alone, and don't re-check, question or ask about it.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-goal"></a>
#### `GOAL` · goal

`GOAL(inputs)[modifiers] → text`

This is the aim the steps serve. Use it to choose between options and to judge when the work is done. It is not a step: don't start on it directly, and don't widen the work to reach all of it in one go.

Example: `GOAL(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: goal.
Step:
1. Goal (GOAL): [on the file `notes.md`] This is the aim the steps serve. Use it to choose between options and to judge when the work is done. It is not a step: don't start on it directly, and don't widen the work to reach all of it in one go.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-settle"></a>
#### `SETTLE` · settle

`SETTLE(inputs)[modifiers] → text`

Before you end, end or wait out every background task and process you started (ones started on purpose to outlive the run excepted) so none is still running. Monitor watchers and tail -f followers count: stop them too. Do not end the run on a background-task notice; the run ends only after its last step.

Example: `SETTLE(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: settle.
Step:
1. Settle (SETTLE): [on the file `notes.md`] Before you end, end or wait out every background task and process you started (ones started on purpose to outlive the run excepted) so none is still running. Monitor watchers and tail -f followers count: stop them too. Do not end the run on a background-task notice; the run ends only after its last step.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-upkeep"></a>
#### `UPKEEP` · upkeep

`UPKEEP(inputs)[modifiers] → text`

Keep this current as the work goes: in the same turn anything it shows changes, update it, with honest status. It stays the one place this is kept, not a copy and not someone's head. Stale is wrong, so fix stale entries the moment you see them.

Example: `UPKEEP(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: upkeep.
Step:
1. Upkeep (UPKEEP): [on the file `notes.md`] Keep this current as the work goes: in the same turn anything it shows changes, update it, with honest status. It stays the one place this is kept, not a copy and not someone's head. Stale is wrong, so fix stale entries the moment you see them.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-read"></a>
#### `READ` · read

`READ(inputs)[modifiers] → text`

Open and read this file (or source) in full now, before the next step, and work from what it says now, not from memory or an older copy of it. If it is missing or can't be read, say so; don't guess its contents.

Example: `READ(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: read.
Step:
1. Read (READ): [on the file `notes.md`] Open and read this file (or source) in full now, before the next step, and work from what it says now, not from memory or an older copy of it. If it is missing or can't be read, say so; don't guess its contents.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-bg"></a>
#### `BG` · background

`BG(inputs)[modifiers] → text`

This work runs too long for one run (about 10 min or more). Start it as a background process, named so it can be found later, writing its results to a file (name it with to=), then end the run without waiting on it. The next run reads that file first and never starts the same work again.

Example: `BG(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: background.
Step:
1. Background (BG): [on the file `notes.md`] This work runs too long for one run (about 10 min or more). Start it as a background process, named so it can be found later, writing its results to a file (name it with to=), then end the run without waiting on it. The next run reads that file first and never starts the same work again.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-stop"></a>
#### `STOP` · stop

`STOP(inputs)[modifiers] → text`

Stop here: don't go on with the work and start nothing new. Do only the steps this rule names after it, then end. Don't look for a way around the stop, and don't ask to go on unless the rule says to.

Example: `STOP(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: stop.
Step:
1. Stop (STOP): [on the file `notes.md`] Stop here: don't go on with the work and start nothing new. Do only the steps this rule names after it, then end. Don't look for a way around the stop, and don't ask to go on unless the rule says to.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-append"></a>
#### `APPEND` · append

`APPEND(inputs)[modifiers] → text`

Add this to the end of one file (name it with to=) as UTF-8, creating it if missing. Keep everything already in it: never rewrite, reorder or drop earlier lines. If focus= names a heading, add it under that heading. For a .json file, add it as one new entry at the end of the file's top-level list and keep the file valid JSON. Change no other file.

Example: `APPEND(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: append.
Step:
1. Append (APPEND): [on the file `notes.md`] Add this to the end of one file (name it with to=) as UTF-8, creating it if missing. Keep everything already in it: never rewrite, reorder or drop earlier lines. If focus= names a heading, add it under that heading. For a .json file, add it as one new entry at the end of the file's top-level list and keep the file valid JSON. Change no other file.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-ramp"></a>
#### `RAMP` · ramp

`RAMP(inputs)[modifiers] → text`

Start with the smallest input that can show whether it works, and run one test at a time. Go to a bigger input only after the smaller one passes; if one fails, fix it at that size before going bigger. Don't start with the full-size run.

Example: `RAMP(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: ramp.
Step:
1. Ramp (RAMP): [on the file `notes.md`] Start with the smallest input that can show whether it works, and run one test at a time. Go to a bigger input only after the smaller one passes; if one fails, fix it at that size before going bigger. Don't start with the full-size run.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-checkpoint"></a>
#### `CHECKPOINT` · checkpoint

`CHECKPOINT(inputs)[modifiers] → text`

Save partial results to a file as you go, after each piece that finishes, not only at the end, so a run that is cut off loses nothing. The next run reads that file first and picks up where it stopped instead of starting over.

Example: `CHECKPOINT(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: checkpoint.
Step:
1. Checkpoint (CHECKPOINT): [on the file `notes.md`] Save partial results to a file as you go, after each piece that finishes, not only at the end, so a run that is cut off loses nothing. The next run reads that file first and picks up where it stopped instead of starting over.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-utf8"></a>
#### `UTF8` · utf8

`UTF8(inputs)[modifiers] → text`

Read and write every text file as UTF-8. Don't save through PowerShell's Set-Content, Out-File or > defaults: they write another encoding and turn emoji and symbols into junk. After each edit, check the file's emoji and special characters are intact and the code still parses (e.g. node --check for .js).

Example: `UTF8(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: utf8.
Step:
1. Utf8 (UTF8): [on the file `notes.md`] Read and write every text file as UTF-8. Don't save through PowerShell's Set-Content, Out-File or > defaults: they write another encoding and turn emoji and symbols into junk. After each edit, check the file's emoji and special characters are intact and the code still parses (e.g. node --check for .js).
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-area"></a>
#### `AREA` · area

`AREA(inputs)[modifiers] → text`

Work only inside this area (the files, folders and code it names). Everything outside it is someone else's finished work: read it if you need to, but don't change, move or delete it, not even through a script. If the job needs a change outside the area, stop and ask first, saying what and why.

Example: `AREA(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: area.
Step:
1. Area (AREA): [on the file `notes.md`] Work only inside this area (the files, folders and code it names). Everything outside it is someone else's finished work: read it if you need to, but don't change, move or delete it, not even through a script. If the job needs a change outside the area, stop and ask first, saying what and why.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-next"></a>
#### `NEXT` · next

`NEXT(inputs)[modifiers] → text`

Take the next step from the plan it names: read that plan file in full now, find its first item that is not done by the plan's own status marks (if items have none, the item the focus names), and do that one item only. If it names several options, do the first concrete one; if it names only a goal, take the smallest step toward that goal and say which step and why. Don't take the step from memory, old notes or your own ideas, and don't start a second item in the same run.

Example: `NEXT(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: next.
Step:
1. Next (NEXT): [on the file `notes.md`] Take the next step from the plan it names: read that plan file in full now, find its first item that is not done by the plan's own status marks (if items have none, the item the focus names), and do that one item only. If it names several options, do the first concrete one; if it names only a goal, take the smallest step toward that goal and say which step and why. Don't take the step from memory, old notes or your own ideas, and don't start a second item in the same run.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-rootfix"></a>
#### `ROOTFIX` · root-fix

`ROOTFIX(inputs)[modifiers] → text`

Before fixing a failure, name what produces it and what else that cause hits. Fix that whole class with one rule; only if it is truly a one-off, fix just this case and say it is a one-off. Look for the members of the class nobody has tested yet and check them. Then say the fix level (this case, the class, or the cause) and what is left.

Example: `ROOTFIX(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: root-fix.
Step:
1. Root-fix (ROOTFIX): [on the file `notes.md`] Before fixing a failure, name what produces it and what else that cause hits. Fix that whole class with one rule; only if it is truly a one-off, fix just this case and say it is a one-off. Look for the members of the class nobody has tested yet and check them. Then say the fix level (this case, the class, or the cause) and what is left.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="verb-method"></a>
#### `METHOD` · by-method

`METHOD(inputs)[modifiers] → text`

Reason by a written method: name each step's kind of reasoning (deduce, induce, abduce, analogize, cause, plan) and run that kind's check. Check anything checkable by running it before calling it done. When stuck or the result disappoints, run the fixedness counters (generic parts, out of context, needed properties then search, past the first ideas, question the method) and keep searching before saying it can't be done. Keep chains short with a check after each step. Say your confidence and what you did not search.

Example: `METHOD(@notes.md)`

<details><summary>The prompt it compiles to</summary>

```text
Task: by-method.
Step:
1. By-method (METHOD): [on the file `notes.md`] Reason by a written method: name each step's kind of reasoning (deduce, induce, abduce, analogize, cause, plan) and run that kind's check. Check anything checkable by running it before calling it done. When stuck or the result disappoints, run the fixedness counters (generic parts, out of context, needed properties then search, past the first ideas, question the method) and keep searching before saying it can't be done. Keep chains short with a check after each step. Say your confidence and what you did not search.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="macros"></a>
## 3. Standard macros

A macro is one name for a whole process. Use it like a verb. Define your own with `NAME(x) ≜ steps` (ASCII `::=`), or give it a symbol name like `⟦⚡⟧`. Modifiers on a macro call go to its last step.

| Macro | Does | Expands to |
|---|---|---|
| `RUBRIC(x)` | A problem-solving rubric: decompose, find how nature solves it, look for a provable boundary, else a workaround, then first principles | `DCMP(x) ▷ ANLG ▷ BOUND ▷ WORK ▷ FIRST` |
| `SCIENCE(x)` | turn a claim into a falsifiable, testable experiment | `HYP(x) ▷ EXP ▷ THREAT ▷ METR` |
| `RESEARCH(x)` | from what's known to what to test next | `LIT(x) ▷ SOTA ▷ OPEN ▷ HYP ▷ EXP` |
| `LEARN(x)` | learn a topic: roadmap, lesson, quiz, flashcards, review schedule | `ROAD(x) ▷ TEACH ▷ QUIZ ▷ FLASH ▷ SRS` |
| `MASTER(x)` | fast learning: three rounds of teach-drill-quiz, then spaced repetition | `ROAD(x) ▷ (TEACH ▷ DRILL ▷ QUIZ) ↻ 3 ▷ SRS` |
| `SHIP(x)` | get code ready to ship: review, fix, test, document | `REV(x)[bugs] ▷ FIX ▷ TEST ▷ DOC` |
| `HARDEN(x)` | make it safe: security review, risks, fixes, tests | `SEC(x) ▷ RISK ▷ FIX ▷ TEST` |
| `DEEPDIVE(x)` | understand something fully: summary, the layer underneath, what's missing, what to ask | `SUM(x) ▷ DEEP ▷ GAP ▷ QS` |
| `CHOOSEWELL(x)` | a decision: options, trade-offs, pre-mortem, one recommendation | `ALT(x) ▷ TRADE ▷ PREM ▷ REC` |
| `TRUTH(x)` | how true is it: fact-check, contradictions, honest status | `FACT(x) ▷ CONS ▷ STATUS` |
| `REFOCUS(x)` | A direction check: still on goal, what's needed, what first | `DRIFT(x) ▷ NEED ▷ PRIO` |
| `POLISH(x)` | two rounds of critique-and-rewrite, then trim | `(CRIT(x) ▷ REWR) ↻ 2 ▷ CUT` |
| `BOTHSIDES(x)` | weigh it fairly: the critique and the strongest defence, side by side, then a synthesis | `(CRIT(x) ‖ STEEL(x)) ▷ SYNTH` |

#### `RUBRIC(x)`

A problem-solving rubric: decompose, find how nature solves it, look for a provable boundary, else a workaround, then first principles.

`RUBRIC(x) ≜ DCMP(x) ▷ ANLG ▷ BOUND ▷ WORK ▷ FIRST`

<details><summary>The prompt RUBRIC(@notes.md) compiles to</summary>

```text
Task: decompose → analogy → bound → workaround → first-principles.
Steps (each step works on the result of the step before):
1. RUBRIC (A problem-solving rubric: decompose, find how nature solves it, look for a provable boundary, else a workaround, then first principles), in these steps:
  1.1. Decompose (DCMP): [on the file `notes.md`] Break it down into its parts, and those into smaller parts, until each part is simple.
  1.2. Analogy (ANLG): Find how nature or existing systems solve the same problem, and what carries over.
  1.3. Bound (BOUND): Find a provable limit: what can't be done here, or the best that is possible, and why.
  1.4. Workaround (WORK): Find workarounds where no full solution exists; label each WORKAROUND and say what it costs.
  1.5. First-principles (FIRST): Rebuild it from first principles: the basic truths, and what follows from them, ignoring how it is usually done.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

#### `SCIENCE(x)`

turn a claim into a falsifiable, testable experiment.

`SCIENCE(x) ≜ HYP(x) ▷ EXP ▷ THREAT ▷ METR`

<details><summary>The prompt SCIENCE(@notes.md) compiles to</summary>

```text
Task: hypothesis → experiment → threats → metrics.
Steps (each step works on the result of the step before):
1. SCIENCE (turn a claim into a falsifiable, testable experiment), in these steps:
  1.1. Hypothesis (HYP): [on the file `notes.md`] State falsifiable hypotheses about it, each with the result that would prove it wrong.
  1.2. Experiment (EXP): Design an experiment to test it: question, hypothesis, variables, metrics, baselines, ablations, seeds and the pass bar.
  1.3. Threats (THREAT): List the threats to validity: confounds, leaks, small samples, and anything else that could make the result wrong.
  1.4. Metrics (METR): Pick the metrics that show whether it works: how to measure each, and what counts as good.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

#### `RESEARCH(x)`

from what's known to what to test next.

`RESEARCH(x) ≜ LIT(x) ▷ SOTA ▷ OPEN ▷ HYP ▷ EXP`

<details><summary>The prompt RESEARCH(@notes.md) compiles to</summary>

```text
Task: literature → state-of-the-art → open-problems → hypothesis → experiment.
Steps (each step works on the result of the step before):
1. RESEARCH (from what's known to what to test next), in these steps:
  1.1. Literature (LIT): [on the file `notes.md`] Review what is known about it: the key works, what each found, and where they disagree.
  1.2. State-of-the-art (SOTA): Summarize the state of the art: the best current methods, their results and their limits.
  1.3. Open-problems (OPEN): List the open problems: what nobody has solved yet, and why each is hard.
  1.4. Hypothesis (HYP): State falsifiable hypotheses about it, each with the result that would prove it wrong.
  1.5. Experiment (EXP): Design an experiment to test it: question, hypothesis, variables, metrics, baselines, ablations, seeds and the pass bar.
Output: a markdown document with headings. Return only the output, with no preamble.
```

</details>

#### `LEARN(x)`

learn a topic: roadmap, lesson, quiz, flashcards, review schedule.

`LEARN(x) ≜ ROAD(x) ▷ TEACH ▷ QUIZ ▷ FLASH ▷ SRS`

<details><summary>The prompt LEARN(@notes.md) compiles to</summary>

```text
Task: roadmap → teach → quiz → flashcards → spaced-repetition.
Steps (each step works on the result of the step before):
1. LEARN (learn a topic: roadmap, lesson, quiz, flashcards, review schedule), in these steps:
  1.1. Roadmap (ROAD): [on the file `notes.md`] Lay out a roadmap from zero to mastery: the stages in order, what each covers, and how to know each is done.
  1.2. Teach (TEACH): Teach it as a lesson, from what the learner already knows up to mastery: the idea, an example, practice, then a check.
  1.3. Quiz (QUIZ): Write quiz questions that test real understanding, not recall; put all the answers after all the questions.
  1.4. Flashcards (FLASH): Turn it into flashcards: one fact or idea per card, a short cue on the front and the answer on the back.
  1.5. Spaced-repetition (SRS): Make a spaced-repetition schedule for it: what to review on which day, with gaps that grow as recall gets stronger.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

#### `MASTER(x)`

fast learning: three rounds of teach-drill-quiz, then spaced repetition.

`MASTER(x) ≜ ROAD(x) ▷ (TEACH ▷ DRILL ▷ QUIZ) ↻ 3 ▷ SRS`

<details><summary>The prompt MASTER(@notes.md) compiles to</summary>

```text
Task: roadmap → teach → drill → quiz → spaced-repetition.
Steps (each step works on the result of the step before):
1. MASTER (fast learning: three rounds of teach-drill-quiz, then spaced repetition), in these steps:
  1.1. Roadmap (ROAD): [on the file `notes.md`] Lay out a roadmap from zero to mastery: the stages in order, what each covers, and how to know each is done.
  1.2. Repeat these 3 times, each round working on the result of the round before (the first on the result of the step before):
    1.2.1. Teach (TEACH): [on the result of the round before] Teach it as a lesson, from what the learner already knows up to mastery: the idea, an example, practice, then a check.
    1.2.2. Drill (DRILL): Write practice drills for it, from easy to hard, each with its answer.
    1.2.3. Quiz (QUIZ): Write quiz questions that test real understanding, not recall; put all the answers after all the questions.
  1.3. Spaced-repetition (SRS): Make a spaced-repetition schedule for it: what to review on which day, with gaps that grow as recall gets stronger.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

#### `SHIP(x)`

get code ready to ship: review, fix, test, document.

`SHIP(x) ≜ REV(x)[bugs] ▷ FIX ▷ TEST ▷ DOC`

<details><summary>The prompt SHIP(@notes.md) compiles to</summary>

```text
Task: review → fix → tests → document.
Steps (each step works on the result of the step before):
1. SHIP (get code ready to ship: review, fix, test, document), in these steps:
  1.1. Review (REV): [on the file `notes.md`] Review it critically and list concrete problems. For each: where it is, what is wrong, why it matters. Focus on: bugs.
  1.2. Fix (FIX): Fix the errors in it and change nothing else. Then list each fix in one line.
  1.3. Tests (TEST): Write tests for it: normal cases, edge cases and failure cases.
  1.4. Document (DOC): Write documentation for it: what it is, how to use it, inputs, outputs, examples.
Output: a markdown document with headings. Return only the output, with no preamble.
```

</details>

#### `HARDEN(x)`

make it safe: security review, risks, fixes, tests.

`HARDEN(x) ≜ SEC(x) ▷ RISK ▷ FIX ▷ TEST`

<details><summary>The prompt HARDEN(@notes.md) compiles to</summary>

```text
Task: security-review → risks → fix → tests.
Steps (each step works on the result of the step before):
1. HARDEN (make it safe: security review, risks, fixes, tests), in these steps:
  1.1. Security-review (SEC): [on the file `notes.md`] Check its security: what can be attacked, how, how badly, and the fix.
  1.2. Risks (RISK): List its risks: what could go wrong, how likely, how bad, and how to prevent it.
  1.3. Fix (FIX): Fix the errors in it and change nothing else. Then list each fix in one line.
  1.4. Tests (TEST): Write tests for it: normal cases, edge cases and failure cases.
Output: code only, in one fenced code block. Return only the output, with no preamble.
```

</details>

#### `DEEPDIVE(x)`

understand something fully: summary, the layer underneath, what's missing, what to ask.

`DEEPDIVE(x) ≜ SUM(x) ▷ DEEP ▷ GAP ▷ QS`

<details><summary>The prompt DEEPDIVE(@notes.md) compiles to</summary>

```text
Task: summarize → go-deeper → gaps → questions.
Steps (each step works on the result of the step before):
1. DEEPDIVE (understand something fully: summary, the layer underneath, what's missing, what to ask), in these steps:
  1.1. Summarize (SUM): [on the file `notes.md`] Summarize it: the main points only.
  1.2. Go-deeper (DEEP): Go one level deeper than the input: the mechanisms, edge cases and finer distinctions underneath it.
  1.3. Gaps (GAP): Find what is missing: cases, steps, parts or facts it needs but lacks.
  1.4. Questions (QS): Write the questions that most need answering about it.
Output: a bulleted list, one item per line. Return only the output, with no preamble.
```

</details>

#### `CHOOSEWELL(x)`

a decision: options, trade-offs, pre-mortem, one recommendation.

`CHOOSEWELL(x) ≜ ALT(x) ▷ TRADE ▷ PREM ▷ REC`

<details><summary>The prompt CHOOSEWELL(@notes.md) compiles to</summary>

```text
Task: alternatives → trade-offs → pre-mortem → recommend.
Steps (each step works on the result of the step before):
1. CHOOSEWELL (a decision: options, trade-offs, pre-mortem, one recommendation), in these steps:
  1.1. Alternatives (ALT): [on the file `notes.md`] Give alternative ways to do it, each with its main trade-off.
  1.2. Trade-offs (TRADE): Lay out the trade-offs: what each choice gains and what it costs.
  1.3. Pre-mortem (PREM): Imagine it has already failed: list the most likely reasons, and how to prevent each.
  1.4. Recommend (REC): Give one recommendation and the reason. No survey of options.
Output: plain prose. Return only the output, with no preamble.
```

</details>

#### `TRUTH(x)`

how true is it: fact-check, contradictions, honest status.

`TRUTH(x) ≜ FACT(x) ▷ CONS ▷ STATUS`

<details><summary>The prompt TRUTH(@notes.md) compiles to</summary>

```text
Task: fact-check → consistency → honest-status.
Steps (each step works on the result of the step before):
1. TRUTH (how true is it: fact-check, contradictions, honest status), in these steps:
  1.1. Fact-check (FACT): [on the file `notes.md`] Fact-check each claim in it: true, false or unverifiable, with the reason.
  1.2. Consistency (CONS): Find where it contradicts itself or the given source.
  1.3. Honest-status (STATUS): Label each part with its honest status, SOLVED, PARTIAL, WORKAROUND, WIP or OPEN, with the evidence for the label.
Output: a markdown table. Return only the output, with no preamble.
```

</details>

#### `REFOCUS(x)`

A direction check: still on goal, what's needed, what first.

`REFOCUS(x) ≜ DRIFT(x) ▷ NEED ▷ PRIO`

<details><summary>The prompt REFOCUS(@notes.md) compiles to</summary>

```text
Task: direction-check → need-check → prioritize.
Steps (each step works on the result of the step before):
1. REFOCUS (A direction check: still on goal, what's needed, what first), in these steps:
  1.1. Direction-check (DRIFT): [on the file `notes.md`] Check the work is still aimed at the goal: what advances it, what is a side track, and what to stop.
  1.2. Need-check (NEED): For each part ask: does it actually need this? Keep, cut or simplify each one, with why.
  1.3. Prioritize (PRIO): Order the items by what should be done first: impact against effort.
Output: a numbered list, one item per line. Return only the output, with no preamble.
```

</details>

#### `POLISH(x)`

two rounds of critique-and-rewrite, then trim.

`POLISH(x) ≜ (CRIT(x) ▷ REWR) ↻ 2 ▷ CUT`

<details><summary>The prompt POLISH(@notes.md) compiles to</summary>

```text
Task: critique → rewrite → shorten.
Steps (each step works on the result of the step before):
1. POLISH (two rounds of critique-and-rewrite, then trim), in these steps:
  1.1. Repeat these 2 times, each round working on the result of the round before (the first on the input given after this prompt):
    1.1.1. Critique (CRIT): [on the result of the round before, and the file `notes.md`] Critique it: its strongest and weakest points, with reasons.
    1.1.2. Rewrite (REWR): Rewrite it in the requested way, keeping its meaning.
  1.2. Shorten (CUT): Shorten it by removing what is least needed, wording kept where possible.
Output: plain prose. Return only the output, with no preamble.
```

</details>

#### `BOTHSIDES(x)`

weigh it fairly: the critique and the strongest defence, side by side, then a synthesis.

`BOTHSIDES(x) ≜ (CRIT(x) ‖ STEEL(x)) ▷ SYNTH`

<details><summary>The prompt BOTHSIDES(@notes.md) compiles to</summary>

```text
Task: critique → steelman → synthesize.
Steps (each step works on the result of the step before):
1. BOTHSIDES (weigh it fairly: the critique and the strongest defence, side by side, then a synthesis), in these steps:
  1.1. Do these separately, each on the input given after this prompt; then pass all of their results on, labelled:
    1.1a.1. Critique (CRIT): [on the file `notes.md`] Critique it: its strongest and weakest points, with reasons.
    1.1b.1. Steelman (STEEL): [on the file `notes.md`] Give the strongest, fairest version of the other side's argument.
  1.2. Synthesize (SYNTH): Synthesize the inputs into one new idea that none of them states alone.
Output: plain prose. Return only the output, with no preamble.
```

</details>

<a id="modifiers"></a>
## 4. Modifiers

Inside `[ ]` after a verb. `name=value`, `name≤value` / `≥` / `<` / `>` / `≠`, a bare word (short for `focus=word`), a bare flag, or a `"free instruction"`. `|` means or: `by=speed|cost`.

| Modifier | What it does | What the prompt says |
|---|---|---|
| `len` | length limit | Keep it {op} {value}. |
| `n` | how many items | Give {op} {value} items. |
| `focus` | what to look at | Focus on: {value}. |
| `keep` | what must not change | Do not change: {value}. |
| `skip` | what to leave out | Leave out: {value}. |
| `sev` | severity threshold (low, med, high, crit) | Only include severity {op} {value}. |
| `tone` | voice | Use a {value} tone. |
| `aud` | who it's for | Write for: {value}. |
| `lang` | language | Use the language: {value}. |
| `depth` | how deep, 1 (surface) to 3 (exhaustive) | Depth {value} of 3 (1 = surface, 3 = exhaustive). |
| `by` | criteria to judge by | Judge by: {value}. |
| `as` | target form or style | Make it as: {value}. |
| `from` | starting form, for conversions | It is currently: {value}. |
| `conf` | state confidence | State your confidence (0-100%) for each claim. |
| `cite` | cite where each point comes from | Cite where each point comes from (file:line, or source). |
| `why` | give the reason for each item | Give the reason for each item. |
| `ex` | include examples | Include {value} example(s). |
| `strict` | no guessing; say unknown instead | Do not guess. If something is unknown, say unknown. |
| `level` | learner or reader level (beginner, intermediate, expert, or 0-10) | Pitch it at level: {value}. |
| `field` | the field or domain to work in | Work in the field of: {value}. |
| `method` | the method or technique to use | Use this method: {value}. |
| `notation` | maths notation (plain, latex, ascii) | Write maths in {value} notation. |
| `budget` | a limit on time, steps or cost | Stay within this budget: {value}. |
| `goal` | what the result is for | The result is for: {value}. |
| `show` | show the working | Show your working. |
| `honest` | label how sure each part is (SOLVED / PARTIAL / WORKAROUND / WIP / OPEN) | Label each part's honest status: SOLVED, PARTIAL, WORKAROUND, WIP or OPEN. |
| `to` | where the result goes (a file path) | The file: {value}. |
| `at` | where in the reply it goes (e.g. the last line, on its own) | Put it here in your reply: {value}. |

<a id="outputs"></a>
## 5. Output types

After `→` at the end of a line.

| Type | The answer comes as |
|---|---|
| `text` | plain prose |
| `list` | a bulleted list, one item per line |
| `num` | a numbered list, one item per line |
| `table` | a markdown table |
| `code` | code only, in one fenced code block |
| `json` | valid JSON only, no other text |
| `yn` | the word yes or no on the first line, then one line saying why |
| `score` | a number from 0 to 10 on the first line, then one line saying why |
| `md` | a markdown document with headings |
| `tree` | an indented outline, parents above their children |
| `diff` | a unified diff of the changes only |
| `latex` | LaTeX maths only |
| `csv` | CSV with a header row |
| `yaml` | valid YAML only |
| `cards` | flashcards, one per line as: front | back |
| `mermaid` | a Mermaid diagram in one fenced code block |

<a id="units"></a>
## 6. Units

On numbers in modifiers: `len≤100w`.

| Unit | Means |
|---|---|
| `w` | words |
| `s` | sentences |
| `l` | lines |
| `p` | paragraphs |
| `c` | characters |
| `i` | items |
| `t` | tokens |
| `m` | minutes |
| `h` | hours |
