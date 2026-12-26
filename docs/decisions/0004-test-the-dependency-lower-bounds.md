---
status: "accepted"
date: 2026-12-23
decision-makers: Chuck Daniels
---

# Test the Dependency Lower Bounds

## Context and Problem Statement

A dependency's lower bound in `pyproject.toml` promises that the library works with that
release. A consumer whose other packages cap a dependency below its newest release gets
an older one, possibly the lower bound itself. CI and contributors, though, run the
releases that `uv.lock` pins, which are the newest. So a lower bound that nothing tests
stays in `pyproject.toml` after the code starts to need a newer release, and only a
consumer finds out. How should the library choose its lower bounds, test them, and keep
`uv.lock` current without raising them?

## Decision Drivers

* **Honest bounds.** Should run the tests with each lower bound, because a consumer can
  get that release, and a bound that nothing tests can stop being true without any
  change to it.
* **Consumer reach.** Should keep each lower bound as low as the APIs that the library
  uses allow, because each package's range has to agree with a consumer's own
  requirements.
* **Current lock.** Should keep `uv.lock` at the newest releases, indirect dependencies
  included, so that CI tests what a fresh install gets.
* **Delayed adoption.** Should adopt a release of a dependency, an action, or a hook
  only once it is at least 7 days old, so that a compromised or soon-yanked release has
  time to be caught before the checks here run it.

## Considered Options

* Test the locked releases only
* Raise each lower bound to the locked release on every update
* Test both ends of each range, with the lower-bound job informational
* Test the lower bounds on every supported Python
* Test both ends of each range, both blocking, and update only `uv.lock`

## Decision Outcome

Chosen option: "Test both ends of each range, both blocking, and update only `uv.lock`",
because it is the only option that meets both **Honest bounds** and **Consumer reach**
without also testing whether each old release installs on Pythons that it predates. CI
runs the tests with every lower bound, and only a maintainer raises one.

* A lower bound is the lowest release known to have the APIs and behaviors that the
  library uses and a wheel for the oldest supported Python (ADR-0003), because a
  consumer on that Python must be able to install it. CI does not test the lower bounds
  on newer Pythons, because the tests on the oldest one already exercise the library's
  use of each dependency at its lower bound, and whether an old release installs on a
  Python that it predates depends on that release, not on this library.
* CI's `test` job runs `highest`, the releases in `uv.lock`, on every supported Python,
  and `lowest-direct`, each direct dependency at its lower bound and the rest at their
  newest, on the oldest supported Python. Both are required, so a failure in either
  fails the "Required checks" status.
* The dev group's lower bounds must install on the oldest supported Python, because the
  `lowest-direct` job installs the whole dev group at its lower bounds. Of the dev
  tools, that job runs only pytest and coverage.
* Dependabot updates `uv.lock` only (`versioning-strategy: lockfile-only`), weekly, so
  it never raises a bound in `pyproject.toml`. A monthly workflow runs
  `uv lock --upgrade` and opens a pull request for what Dependabot leaves stale:
  indirect dependencies, and any package whose newest release needs a newer Python than
  the oldest supported one (**Current lock**).
* Every version update, and every resolution that uv runs, waits until a release is 7
  days old (**Delayed adoption**). `exclude-newer = "7 days"` in `[tool.uv]` sets the
  window for uv, each Dependabot `cooldown` sets it for Dependabot's version updates,
  and `update.cooldown_days` in `.pre-commit-config.yaml` sets it for the hooks' revs.
  Every Python tool that the checks run comes from `uv.lock`, is built into prek, or
  comes from a hook whose rev pins one release without dependencies (zizmor), so the
  window covers each one. CI's uv comes from the pinned setup-uv release, which waits
  out the window too. A contributor's own uv does not, because each contributor updates
  it themselves. A Dependabot security update for an action does not wait, because a
  cooldown applies to version updates only, and uv does not resolve actions.

### Consequences

* Good, because CI fails as soon as the code needs more than a lower bound provides,
  before a consumer finds out.
* Good, because a consumer can install the library with the oldest releases that the
  library's code allows, and no update narrows that range.
* Good, because the `highest` jobs test the releases that a fresh install gets, apart
  from those still inside the 7-day window.
* Bad, because a new release of an indirect dependency can clash with an old lower bound
  and fail the blocking `lowest-direct` job without any change here. A maintainer then
  raises that bound or changes the code, which is the decision this ADR leaves to a
  person.
* Bad, because no job runs the lower bounds on a newer Python, so a consumer on a newer
  Python whose other packages cap a dependency at its lower bound gets a combination
  that CI does not test, and that release may not ship a wheel for that Python.
* Bad, because uv applies the 7-day window to every resolution in the project,
  Dependabot's security updates included, so a security fix waits up to 7 days, unless a
  maintainer adds `exclude-newer-package = { <name> = false }` to `[tool.uv]` and
  removes it once the release is 7 days old.

### Confirmation

* The `test` job in `.github/workflows/ci.yml` runs `highest` on every supported Python
  and `lowest-direct` on the oldest, and the "Required checks" job fails when either
  does.
* The `lowest-direct` job reinstalls its releases with `--no-build`, which fails when
  one of them does not have a wheel for the oldest supported Python.
* `.github/dependabot.yml` sets `versioning-strategy: lockfile-only` for uv.
* The `cooldowns-must-match` hook in `.pre-commit-config.yaml` fails when
  `exclude-newer`, prek's `cooldown_days`, or every Dependabot `cooldown` is not 7 days.
  The zizmor hook fails when a Dependabot ecosystem does not set a cooldown, or sets one
  shorter than 7 days.
* The tests pass with lark 1.1.3, its lower bound, and a branch that lowers the bound to
  1.1.2 fails the `lowest-direct` job. lark 1.1.2 imports `sre_parse`, which Python 3.15
  does not have. On Python 3.11, where the job runs, that import raises a
  `DeprecationWarning`, and the tests turn warnings into errors. The failure also shows
  that the job installs the lower bounds rather than the locked releases.

## Pros and Cons of the Options

### Test the locked releases only

* Good, because it needs one test job per Python, and nothing else.
* Bad, because no job runs a lower bound, so a bound stays in `pyproject.toml` after the
  code needs a newer release (**Honest bounds**).

### Raise each lower bound to the locked release on every update

Dependabot's `versioning-strategy: increase` rewrites the bound in `pyproject.toml` with
each update, so the bound always equals the locked release.

* Good, because the `highest` jobs run each lower bound, since it is the locked release.
* Bad, because each update narrows the range that a consumer can install, whether or not
  the code needs the newer release (**Consumer reach**).

### Test both ends of each range, with the lower-bound job informational

* Good, because a new indirect release that clashes with an old lower bound does not
  block unrelated pull requests.
* Bad, because a failure that blocks nothing gets read late or never, so the bound is no
  more trustworthy than an untested one (**Honest bounds**).

### Test the lower bounds on every supported Python

* Good, because it would also show that each lower bound installs and works on each
  newer Python.
* Bad, because once a lower bound's release does not install or work on a new Python,
  the job would fail because of that release rather than this library's code, and
  keeping the job passing would take a lower bound per Python.

### Test both ends of each range, both blocking, and update only `uv.lock`

The chosen option. Its "Consequences" section lists its pros and cons.

## More Information

To run the tests with the lower bounds, use a throwaway copy of the repository, because
a sync in another resolution mode rewrites `uv.lock`:

```sh
UV_RESOLUTION=lowest-direct uv run --python 3.11 pytest
```
