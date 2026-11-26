# PQL — Prompt Query Language

PQL is a short, math-like language for requests to AI models. One line of PQL compiles to one full,
plain-English prompt. Compiling is a pure function (no clock, no randomness, no model), so the same line
always gives the same prompt, byte for byte.

```
∀ f ∈ @src/*.py : REV(f)[bugs, sev≥high] → table
```

reads "for each Python file in src, review it for bugs, severity at least high, answer as a table", and
compiles to a complete prompt that says exactly that. Every symbol has a plain-keyboard spelling too:
`each f in @src/*.py : review(f)[bugs, sev>=high] -> table` means the same thing.

The standard library has 182 verbs (review, summarize, compare, prove, teach, simulate...), 13 macros,
modifiers and output types. The grammar and the v1.0 verbs are frozen, so a line written today compiles
the same way later.

## Install

Python 3.9 or newer, no dependencies.

```
git clone <this repo> pql
cd pql
pip install -e .
```

This gives a `pql` command (`python -m pql` works too).

## Example

```
$ pql 'SUM(@notes.md)[len≤100w] ▷ TRANS[lang=es] → list'
```

From Python:

```python
import pql

r = pql.compile_pql("∀ f ∈ @src/*.py : REV(f)[bugs, sev≥high] → table")
print(r["prompt"])      # the full plain-English prompt
print(r["canonical"])   # the tidy normal form of the line
print(r["warnings"])    # anything suspicious, e.g. an unknown modifier
```

A file of standing rules and macros (see `examples/rules.pql`):

```
pql examples/rules.pql
```

Other modes: `pql --fmt LINE` (canonical form), `pql --explain NAME` (what a verb, macro or symbol means,
with a worked example), `pql --suggest FILE` (free-text steps a library verb could say better),
`pql --diff OLD.pql NEW.pql`, `pql --help`.

## Run the tests

```
python tests/test_pql.py     # compiler tests
python bench.py              # bench suites in tests/*.json (starter + one test per library verb)
python bench.py coverage     # every library verb has a bench test
python freeze.py             # grammar, symbol table and v1.0 verbs unchanged
```

`python make_docs.py` regenerates `doc/reference.md` from the library; the tests fail if it is out of date.

## Docs

- [doc/guide.md](doc/guide.md): how to use it.
- [GRAMMAR.md](GRAMMAR.md): the exact grammar.
- [doc/reference.md](doc/reference.md): every verb, macro, modifier and output type, each with the prompt it makes.
- [doc/whitepaper.md](doc/whitepaper.md): why PQL exists, how it works, where it is going.

## License

MIT. See [LICENSE](LICENSE).
