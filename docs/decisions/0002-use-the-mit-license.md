---
status: "accepted"
date: 2026-12-23
decision-makers: Chuck Daniels
---

# Use the MIT License

## Context and Problem Statement

This project is an open source library that starts under its author's GitHub account,
`chuckwondo`, and is meant to move to the `developmentseed` organization later. Its
license has to suit both homes, because changing the license of a published library
requires the agreement of everyone who holds copyright in it. Which license should it
use, and under whose name should it publish before the move?

## Decision Drivers

* **Handover.** Should let the project move to `developmentseed` without a license
  change.
* **Compatibility.** Should not keep a project from depending on this library because of
  the project's own license.
* **Light duties.** Should ask little of someone who redistributes the library or copies
  its code.
* **Patent protection.** Should give adopters a license to the patent claims that a
  contribution infringes.

## Considered Options

* MIT License
* BSD 3-Clause License
* Apache License, Version 2.0

## Decision Outcome

Chosen option: "MIT License", because it meets **Handover**, **Compatibility**, and
**Light duties**, and most of Development Seed's Python libraries use it. It does not
meet **Patent protection**, which matters less here, because the library reads a text
format that a public standard defines.

The project publishes to PyPI from `chuckwondo`, and does not wait for the move.
`LICENSE` reads "Copyright (c) 2026 Chuck Daniels".

### Consequences

* Good, because the move does not change the license.
* Good, because users can install the library before the move.
* Neutral, because each release made before the move keeps its copyright line and its
  `chuckwondo` URLs, which are accurate for that release.
* Bad, because an adopter's protection from a contributor's patents rests on an implied
  license at most.

### Confirmation

`pyproject.toml` declares `license = "MIT"`, and `license-files` puts `LICENSE` in every
release.

## Pros and Cons of the Options

### MIT License

The chosen option.

* Good, because it is short, and it is compatible with GPLv2.
* Good, because it asks redistributors only to keep the copyright and permission notice.
* Bad, because it does not mention patents.

### BSD 3-Clause License

* Good, because it is short and compatible with GPLv2, like MIT.
* Neutral, because its third clause (no use of the contributors' names to endorse
  derived products) adds little for a library.
* Bad, because, like MIT, it does not mention patents.

### Apache License, Version 2.0

* Good, because it gives every user an explicit patent license from each contributor,
  and ends that license for anyone who sues claiming that the library infringes a
  patent.
* Bad, because a GPLv2-only project cannot combine it with its own code.
* Bad, because someone who redistributes a modified file has to mark it as changed.

## More Information

On 2026-12-23, `developmentseed` had 125 public, unarchived repositories whose main
language is Python and for which GitHub reported a license. 105 of them used MIT, 5 used
a BSD license, and 9 used the Apache License, Version 2.0.
