# PQL — Prompt Query Language: grammar v1.0 (frozen)

Docs: `doc/guide.md`, `doc/reference.md` (every verb, macro, modifier and output type), `doc/whitepaper.md`.

## Frozen at v1.0

The grammar below (the `statement := ...` block), the symbol table in `pql/stdlib.json` (`syntax`) and the 182 v1.0 verb
codes and words are fixed in `frozen_v1.0.json`. `tests/test_pql.py` and `python freeze.py` fail if any of them changes,
so a PQL line written for v1.0 compiles the same way later. What can still change without a new version: new verbs,
modifiers, output types and macros (each new verb needs a bench test: `python bench.py coverage` lists any without one),
better wording of a verb's meaning, warnings and docs. Changing the grammar, a symbol, or removing or renaming a v1.0
verb needs a new version (v1.1 adds, v2.0 breaks), then `python freeze.py --write` writes the new frozen file.

One line of PQL compiles to one full plain-English prompt. The same PQL always gives the same
prompt. The verbs, modifiers and output types are in `pql/stdlib.json` (the standard library).
The compiler is the `pql` package. The tests are `tests/test_pql.py` and the bench suites in `tests/`.

## A statement

```
statement  := rule | definition | [$name :=] [∀ x ∈ target :] chain [→ output]
rule       := ID ⊢ ["trigger" ⇒] [□ | ¬] chain        -- a standing rule; ¬ A ▷ B here = never A, then B; ¬ ( A ▷ B ) = never any
definition := NAME[(params)] ≜ chain               -- also ::= ; NAME may be ⟦any symbols⟧
chain      := unit { ▷ unit | ? unit [: unit] }     -- ? : after a yes/no step: if / else
unit       := composed { ‖ composed }              -- ‖ (also ||): at the same time, separately
composed   := looped { ∘ looped }                  -- maths order: f ∘ g runs g first
looped     := term [↻ N | ↻ "until ..."]           -- ↻ (also loop): repeat N times (1-100) or until (at most 10)
term       := [¬] VERB[(inputs)][modifiers] | MACRO[(inputs)][modifiers] | ( chain )   -- ¬ on one verb step: never do it
```

| Symbol | ASCII / word | Meaning |
|---|---|---|
| `▷` | `\|>` or `>>` | then: the next verb works on this result |
| `∘` | `<<` | compose, maths order: `f ∘ g` runs g first |
| `→` | `->` | output type (`table`, `list`, `yn`, ...) |
| `∀ x ∈ T :` | `each x in T :` | do it for every item in T, separately |
| `∃ x ∈ T :` | `any x in T :` | is it true for at least one item? yes/no, then which |
| `:=` | | name a result: `$s := SUM(@a.md)`, used later as `$s` |
| `≤ ≥ ≠ < > =` | `<= >= !=` | in modifiers: `len≤100w`, `sev≥high` |
| `\|` | | or, in a modifier value: `by=speed\|cost` |
| `‖` | `\|\|` | at the same time: both on the same input; the next step gets both |
| `↻` | `loop` | repeat: `X ↻ 3` or `X ↻ "until it compiles"` |
| `? :` | | if / else after a yes/no step: `CHK(@a) ? REV : TEST` |
| `≜` | `::=` | define a macro: `AUDITALL(x) ≜ REV(x) ▷ FIX` (defining a name twice warns: the later one replaces the earlier; a macro this file defines but nothing calls warns, since its steps never reach the prompt) |
| `⟦…⟧` | | a symbol name for a macro: `⟦⚡⟧ ≜ SUM ▷ CUT` |
| `⊢` | `\|-` | a standing rule: `R5 ⊢ "a claim can be checked" ⇒ □ VERIF` (reusing an id warns) |
| `⇒` | `=>` | when this happens, the rule applies |
| `□` | `always` | always do these steps |
| `¬` | `never` | right after `⊢` or `⇒`: never do this. Followed by `▷`, it covers only its first verb step and the rest are orders, as people read it: `R3 ⊢ ¬ DO["use back doors"] ▷ DO["build our own"]` = never use back doors, then build our own (same as `□ ¬ A ▷ B`). To ban several steps at once, group them: `¬ ( A ▷ B )`; the compiler warns when a ¬ covers more than one verb step, counting the steps inside ‖ groups, ? : branches and macros. Before one verb step inside a chain: never do that step, the rest still apply: `R ⊢ □ DO["small inputs first"] ▷ ¬ DO["poll a running test"]`. Only on a single verb (not a group or macro); a ¬ step inside a ¬ rule warns (double negative). In a □ rule, a DO whose text starts with never / don't / do not warns too, suggesting the ¬ step, since a ban hidden in text is invisible to the compiler. When the word after never is not a verb (his/the/a... or a capitalised name: `never PowerShell Set-Content`, `never GitHub`), the hint asks you to put the verb back (`¬ DO["<verb> PowerShell ..."]`) instead of offering a ban on a bare noun. A ¬ rule's steps print as `Never (¬ VERB): ...`, not `Do (DO): ...`. |
| `( )` | | group steps so `‖ ↻ ∘` act on all of them |
| `;` or new line | | next statement |
| `--` | | comment to the end of the line |
| `"..."` | `'...'` | quoted text: a step's words, a trigger, a modifier value. Empty text (`""`, also `@""`) warns with its line, since it would compile to a blank step or a rule with no "when". |
| `USE "file.pql"` | | on its own line: bring in that file's macros (≜ lines) only, not its rules or tasks. Looked up next to the file (`pql --file PATH`), then the working folder. Each file comes in once. |

## Standing rules

Rules compile to a "Standing rules" block placed before any task. A file of only rules and
macros compiles to "keep these in mind and wait for the task". Inside the block a verb's
meaning is spelled out at its first use only; later steps give its name and their own text,
so a long rules file doesn't repeat the same meaning hundreds of times. Tasks still
spell out every step, since each stands alone. The *govern*
verbs in `stdlib.json` (DO, YES, LOG, BACKUP, SAVE, WATCH, LIVE, CLAIM, OPENF, TELL, TESTUI, WRITE, GIVEN, GOAL, SETTLE, UPKEEP, READ, BG, STOP, APPEND, RAMP, CHECKPOINT, UTF8, AREA, NEXT, ROOTFIX, METHOD)
say common working habits of an AI assistant in one word each. A file a model reads *raw* (uncompiled)
should carry each library verb's meaning as `-- VERB X: meaning` lines:
`pql --gloss PATH` prints them. Macros must be defined above their first
use (using one above its ≜ line is an error that names the line it is on), a macro can't call
itself (use ↻ to repeat), and a macro name can't be a verb code or word.

`pql --diff OLD.pql NEW.pql` lists what changed between two versions of a rules file,
by rule ID and macro name: `+` added, `-` removed, `~` changed (only the changed span, as
`[-old-]{+new+}`), plus the size change. Comments and unchanged lines are left out. It reads the
text only, so it works on files that don't compile on their own too.

`pql --explain NAME` looks up one thing in the library: a verb by code or word
(`SETTLE`, `act-as`), a macro, a modifier, an output type, a unit (`l`, or with its number `3l`, `1h`), a verb category (`govern`,
lists its verbs) or a symbol (`▷` or its ASCII `|>`). It
prints what it means, a worked example and the prompt that example compiles to. An unknown name exits 1
with a did-you-mean (`SETTEL` → SETTLE). A name a `.pql` file defines itself (a macro or rule id) is found in
the `.pql` files of the working folder, or in the file given with `--file PATH`.

`pql --suggest PATH` lists `DO["..."]` steps whose text opens with a library verb's word
(`DO["fix the typo"]` → FIX; a verb's stdlib `same_sense` phrasing wins over the first word, so `DO["fix the root"]` → ROOTFIX; two-word words like "root cause" too). A plain DO reaches the prompt as bare
text; the verb would add its spelled-out meaning. Hits are candidates only: the same word can mean
something else (`DO["name its cause"]` is not NAME, which suggests names), so it's a report, not a
compile warning. `compile_pql(...)["suggest"]` carries the same hints (the file's own lines only, not a `USE`'d file's).
It already skips two plain other-sense cases: a particle right after the verb word (`settle on`, `check out`,
`back up`: on up out off down away back upon) and a verb aimed at a listener (`read it to Sam`, `read this
to me`).
A verb's own other meanings live in its stdlib.json entry as `"other_sense"` regexes, matched on the DO text:
NAME has one for the identify sense (`name its kind`, `name each step's check`, `name what broke`), so only
the coin-a-name sense (`name the new module`) is offered. Add a pattern there when a false friend is a
whole class, and `-- keep DO` when it's a one-off line.
DEC means yes/no, so `decide by/which/how/what/between ...` (a choice or a method) is skipped; SOLVE means
work a problem, so `solve them in parallel/together/at once` (a scheduling line) is skipped.
CHK means pass/fail against a condition, so `check how/what/where/who/which/why/when ...` (look into it,
e.g. `check how nature solves the analog`) is skipped; `check the tests pass` is still offered.
So is `check X for work/errors/gaps/missing/stale ...` (search it, e.g. `check the last real
transcript for work that never reached the docs`); `check the build passes for Windows` is still offered.
The mirror is `"same_sense"`: regexes for phrasings of a verb that don't open with its word. UPKEEP has
`keep ... current` and `track ...`, so `DO["keep NOTES.md current"]` is offered as UPKEEP.
Once you've judged a hit and kept the DO, end that line with `-- keep DO` (or `-- keep DO NAME,CHK`
for just those verbs): reruns skip it and show only new candidates. A trailing comment never counts as a
rule change in `--diff`.

`pql --help` (or `-h`) lists every command-line mode above. An unknown option
stops with that list instead of being compiled as PQL.

## A verb

```
VERB(inputs)[modifiers]
```

- **Verb:** the code (`REV`) or its word (`review`), any case. A two-word word takes a hyphen:
  `act-as("a strict editor")` = `ROLE("a strict editor")`.
- **Inputs:** `@path` (a file; `@"path with spaces"`; `*` = all matching files),
  `"text"`, `$name` (an earlier result), `x` (the item of a `∀`), `_` (the input
  given after the prompt). In quoted text only `\"`, `\'` and `\\` are escapes; any
  other backslash is kept, so `"C:\temp\notes"` stays a Windows path. No inputs: the first verb takes the input given after the prompt,
  later verbs take the result before them.
- **Modifiers:** `name=value`, `name≤value`, a bare word (short for `focus=word`), a bare
  modifier with no value (`cite`, `conf`, `why`, `strict`), or a `"free instruction"`. On any verb but DO a free instruction prints as `Specifically: ...` after the verb's meaning (`WATCH["the running test"]` → "...done or failed. Specifically: the running test."); DO's text is the instruction itself and prints as its own sentence, first letter capitalised (`DO["run its START"]` → "...nothing more. Run its START.") unless its first word is code or a path (`pql.py`, `C:\x`, `node --check`), which prints as written; a label colon or inner hyphen is English, not code (`classify:` → "Classify:", `cross-check` → "Cross-check").
- **Numbers with units:** `100w` words, `3s` sentences, `10l` lines, `2p` paragraphs,
  `500c` characters, `5i` items, `200t` tokens, `30m` minutes, `1h` hours
  (`budget≤1h`). Any other unit letter warns and passes through as written.

## Examples

```
∀ f ∈ @src/*.py : REV(f)[bugs, sev≥high] → table
SIMP ∘ SUM(@notes.md)[len≤100w, aud="a 10 year old"] ▷ TRANS[lang=es]
$s := SUM(@a.md); $t := SUM(@b.md); CMP($s, $t)[by=speed|cost] → yn
∃ f ∈ @docs/*.md : CHK(f)["mentions a deadline"]
CTX("we ship Friday") ▷ ROLE("a strict editor") ▷ REV(@plan.md)[depth=3, cite] → table
```

## What's deterministic and what isn't

- **Deterministic:** PQL to prompt. Same text, same prompt, byte for byte. Tested.
- **Canonical form:** every PQL line has one normal spelling (math symbols, verb codes).
  It compiles to the same prompt.
- **Not deterministic:** the model's answer. PQL fixes what's asked and the output shape.
  It can't fix what the model writes.
- **Token savings:** the compiled prompt is longer than the PQL. Tokens are only saved if
  the model is given the library once (cached) and then sent short PQL lines.
