Check one saved ISBN-10 with weights 10 through 1 and modulus 11.

[![Checks](https://github.com/bde-labs/isbn-10-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/isbn-10-check/actions/workflows/checks.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen)
![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/isbn-10-check isbn-10-check samples/clean.txt
pipx install git+https://github.com/bde-labs/isbn-10-check
python3 -B -m isbn_10_check samples/clean.txt
```

The clean command prints:

```text
isbn-10 0843610727
```

Checking `samples/bad-check.txt` prints `error bad-check`.

## What it checks

The command reads one saved file, removes ASCII spaces and hyphens, and checks the ten characters using modulus 11. The last character may be uppercase `X` for 10. It prints the normalized ISBN on success.

## Scope and non-goals

The command does not check ISBN-13, group or publisher ranges, put hyphens back, or perform a catalogue lookup. It does not strip an ISBN label.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` before submitting changes.
