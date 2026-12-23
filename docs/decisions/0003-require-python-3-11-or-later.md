---
status: "accepted"
date: 2026-12-23
decision-makers: Chuck Daniels
---

# Require Python 3.11 or Later

## Context and Problem Statement

A library's oldest supported Python, its floor, decides who can install it and which
syntax its code can use. The likely users of this library include applications built on
titiler, whose packages require Python 3.11 or later. Python 3.12 added a shorter syntax
for type aliases and generics (PEP 695), which is a syntax error on Python 3.11. Which
Python versions should the library support, and when should it drop the oldest one?

## Decision Drivers

* **Consumer reach.** Should include every Python version that titiler, titiler-core,
  and rio-tiler support, because a package that supports a Python version cannot depend
  on a library that excludes it.
* **Security support.** Should not include a Python version that no longer receives
  security fixes.
* **Predictable schedule.** Should raise the floor on dates that consumers can know
  years ahead, rather than whenever a release needs a newer feature.
* **Typing syntax.** Should allow PEP 695 syntax, because it is shorter than the forms
  that it replaces.

## Considered Options

* Python 3.11 or later, raised when CPython ends security support
* Python 3.12 or later, raised when CPython ends security support
* Python 3.13 or later, raised as SPEC 0 recommends

## Decision Outcome

Chosen option: "Python 3.11 or later, raised when CPython ends security support",
because it is the only option that meets **Consumer reach**, and Python 3.11 is the
oldest version that meets **Security support**. Tying the floor to CPython's end of
security support meets **Predictable schedule**, because CPython publishes those dates
years ahead. The cost falls on **Typing syntax**, which affects only how the source
declares an alias or a generic, not what a caller writes.

The first release after CPython ends security support for the floor raises it to the
next version, even when titiler's packages have already raised theirs.

### Consequences

* Good, because titiler, titiler-core, and rio-tiler can depend on the library on every
  Python version that they support.
* Good, because the floor moves on published dates: the first release after 2027-10-31
  requires Python 3.12, and each later version follows a year apart.
* Bad, because PEP 695 syntax is a syntax error on Python 3.11, so type aliases use
  `TypeAlias` until the floor is 3.12.
* Neutral, because the library supports each Python version about two years longer than
  SPEC 0 recommends, which costs CI time.

### Confirmation

* `pyproject.toml` declares `requires-python = ">=3.11"`, and CI tests every Python
  version from the floor to the newest release.
* Each release checks whether CPython has ended security support for the floor version,
  and if it has, that release raises `requires-python` to the next version.

## Pros and Cons of the Options

### Python 3.11 or later, raised when CPython ends security support

The chosen option.

* Good, because it includes every Python version that titiler's packages support.
* Bad, because aliases and generics need the older syntax, as described in the
  consequences.

### Python 3.12 or later, raised when CPython ends security support

* Good, because Python 3.12 is the oldest version that runs PEP 695 syntax.
* Bad, because titiler, titiler-core, and rio-tiler could not depend on the library
  while they support Python 3.11.

### Python 3.13 or later, raised as SPEC 0 recommends

* Good, because it follows SPEC 0, which many scientific Python projects follow.
* Bad, because it excludes both Python 3.11 and Python 3.12, which still receive
  security fixes.

## More Information

On 2026-12-23, the newest releases of titiler (0.25.0), titiler-core (2.5.0), and
rio-tiler (9.6.1) each declared `requires-python = ">=3.11"`.

The dates for each Python version come from
[endoflife.date](https://endoflife.date/python).
[SPEC 0](https://scientific-python.org/specs/spec-0000/) recommends dropping a Python
version three years after its release.

| Python | Released   | Security support ends |
| ------ | ---------- | --------------------- |
| 3.11   | 2022-10-24 | 2027-10-31            |
| 3.12   | 2023-10-02 | 2028-10-31            |
| 3.13   | 2024-10-07 | 2029-10-31            |
| 3.14   | 2025-10-07 | 2030-10-31            |
| 3.15   | 2026-10-09 | 2031-10-31            |

This command fails with a `SyntaxError` on Python 3.11, and runs on Python 3.12 when
`3.11` becomes `3.12`:

```sh
uv run --no-project --python 3.11 python -c "type Name = int"
```
