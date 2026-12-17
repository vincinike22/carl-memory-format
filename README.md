# Carl memory format

An open file format for the memory of a personal AI. Draft v0.

Carl is a home AI computer being built by Bicycle in Vienna. Its memory is not a database inside the device. It is an ordinary folder of text files that a person can open, read and copy without Carl, and that any other program can read. This repository contains the specification of that folder, a checker, tests and two example folders.

The aim: what an assistant learns about a person should outlive the assistant, the model and the company behind it.

## Six principles

1. **Sources are never changed.** Whatever comes in stays verbatim, with date and origin.
2. **Every statement points to its source.** What Carl writes on a topic page carries a reference to where it came from.
3. **Carl does not delete.** Removed files stay in the trash for 30 days.
4. **Everything is readable without Carl.** UTF-8, Markdown, ordinary file formats for originals.
5. **Only the files are the truth.** Search index, embeddings and anything model-specific are derived and can be deleted and rebuilt.
6. **Taking it with you means copying it.** The export is the folder itself.

The specification turns these into 38 checkable rules (R1 to R38).

## Folder layout

```
carl/
  carl.json          format version and the name the person gave Carl
  kern.md            who you are, at most two pages, editable by you
  quellen/           sources, never changed, by year and month
  themen/            topic pages Carl maintains and you may edit
  briefe/            letters Carl has written to you
  werkzeuge/         tools you built together
  papierkorb/        trash, 30 days
  protokoll.jsonl    log of every change: when, which file, from which source, by whom
  .carl/             derived data only (index, embeddings)
```

Folder and field names are German, as is the specification for now.

## Files

| File | What it is |
| --- | --- |
| `format-v0.md` | The specification (German). Section 15 builds a first valid folder in ten minutes. |
| `pruefe_format.py` | Checker. Reads a folder, changes nothing, reports every rule it breaks. Python 3.9+, standard library only, no network. |
| `test_pruefe_format.py` | 169 tests for the checker. |
| `beispiele.py` | Builds and verifies the two example folders. |
| `beispiel-besteht/` | Example that passes. |
| `beispiel-scheitert/` | Example that breaks each rule exactly once, on purpose. |

The example content is invented (bread baking, a community garden). This repository contains no personal data.

## Usage

```
python3 pruefe_format.py beispiel-besteht        # passes: no violation
python3 pruefe_format.py beispiel-scheitert      # 25 violations, one per rule it breaks
python3 -m unittest test_pruefe_format           # 169 tests
python3 beispiele.py                              # rebuilds both examples in a temp folder and checks every expectation
```

Exit codes: 0 checked and valid, 1 checked with at least one violation, 2 not fully checked.

## Status

- v0 is a draft and will change before v1.
- The checker lags the text in a few places. Section 17 of the specification lists each known gap.
- The text is a working version. References such as `kontext/09`, C33 or E9 point to internal notes the draft was written from; they are not part of this repository.
- Not yet specified: how Carl's own software writes into the folder, and an English translation.
- The code was written with AI coding agents and checked against the tests above.

## License

Apache 2.0, see `LICENSE`.

Maintainer: Nico Palmucci, Vienna.
