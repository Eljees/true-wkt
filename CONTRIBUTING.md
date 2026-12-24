# Contributing

This file describes the conventions that a change to `true-wkt` follows, and the checks
that CI runs on each pull request. Running the checks locally first finds a failure
before CI does.

[uv](https://docs.astral.sh/uv/) manages the project's environment. Run each development
tool with `uv run`, e.g., `uv run pytest`, which first installs the project and its
development tools at the versions that `uv.lock` pins.

## Checks

`true-wkt` defines git pre-commit hooks in `.pre-commit-config.yaml`, and
[prek](https://github.com/j178/prek) runs them. They include ruff, which lints and
formats the code, and checks of `uv.lock`, the GitHub workflows, and secrets.

* Install the hooks once per clone with `uv run prek install`. They then run on the
  staged files of each commit, and `uv run prek run --all-files` runs them on every file
  that git tracks, so `git add` a new file before running it.
* A hook that fixes a file, e.g., ruff's formatter, fails the commit and leaves its fix
  unstaged, so `git add` the fix and commit again.
* The hooks leave out the tests and the type checkers, because each depends on the
  Python version. Run them with `uv run pytest`, `uv run mypy`, `uv run basedpyright`,
  `uv run pyrefly check`, and `uv run ty check`. A failure in any but ty fails CI, which
  reports ty's findings without failing.
* CI runs the tests and the type checkers on every supported Python. To apply a newer
  Python's rules locally, pass its version, e.g.,
  `uv run basedpyright --pythonversion 3.15`, `uv run mypy --python-version 3.15`,
  `uv run pyrefly check --python-version 3.15`, or
  `uv run ty check --python-version 3.15`.
* CI also runs the tests on the oldest supported Python with the lower bounds of the
  direct dependencies, and a failure there fails CI (see
  [ADR-0004](docs/decisions/0004-test-the-dependency-lower-bounds.md)). When it fails,
  raise that lower bound or make the code work with it. The ADR's "More Information"
  section shows how to run those tests locally.
* Dependabot updates the hooks' revs. To update them by hand, run `uv run prek update`,
  which picks each hook's newest release that is at least 7 days old and pins its commit
  SHA.

## Design

The architecture decision records (ADRs) in
[`docs/decisions/`](docs/decisions/README.md) record why each hard-to-reverse choice was
made. A pull request that makes a hard-to-reverse choice, or changes one that an ADR
records, records the choice and its reasons in an ADR in the same pull request, as
`docs/decisions/README.md` describes.

## Docstrings

* Write docstrings in Markdown, not reStructuredText, as in the repository's documents.
* Start a function's or a method's summary line with an imperative verb, e.g., "Parse",
  and a property's with a noun phrase, e.g., "The dimension", because a caller reads a
  property as a value. End every summary line with a period. ruff checks the verb, and
  the period everywhere but in a type alias's docstring.
* Write numpy-style sections, e.g., `Parameters`, `Returns`, `Raises`, `Attributes`, and
  `Examples`, each with its title underlined by hyphens.
* Leave the type out of a `Parameters`, an `Attributes`, or a `Returns` entry, because
  the annotation already states it, and no check finds an entry that contradicts the
  annotation. Write a `Returns` entry as a name and a colon, e.g., `geometry :`, because
  in numpy style a name alone is a type.
* Describe a dataclass's fields, or an exception's attributes, in an `Attributes`
  section, without a `Parameters` section, because the constructor stores each argument
  as an attribute of the same name, so a second section would describe each argument
  twice.
* Give every public class, function, method, property, and type alias its own docstring,
  rather than describing it in another's, because an editor shows only a name's own
  docstring when the pointer hovers over the name. ruff does not check this, because
  `pyproject.toml` does not select the rules for missing docstrings (`D1`).
* Describe a private function or method in its docstring, rather than in a comment at
  the top of its body, because an editor shows the docstring there too. Include a
  doctest example that shows its rule. If the example would be too complex, test the
  rule in a test module instead.
* Write a type alias as `Name: TypeAlias = ...`, because the `type` statement is a
  syntax error on Python 3.11, the oldest supported version (see
  [ADR-0003](docs/decisions/0003-require-python-3-11-or-later.md)). Write its docstring
  as a string on the next line. An editor shows it, though `help()` does not.
* Describe each form that a parameter accepts in its `Parameters` entry, and have
  `Returns` say what each form produces.
* Refer only to public names in a public docstring, and write each name as plain code,
  e.g., `` `Geometry` ``, without a link, because a link written in a docstring shows as
  raw markup in `help()`.
* Have each doctest example show the whole value that its expression evaluates to,
  rather than selected fields, so the reader sees the value's full shape and a change to
  any field fails the doctest. Shrink the example's data when the value is too long.
* Keep each line within 88 columns, doctests included, and close a multi-line docstring
  with `"""` on its own line. ruff checks both.

## Names

Before changing a name, a contributor needs to find every use of the name, and a name
with a leading underscore tells them where to look.

* Use a leading underscore in a module-level name when only its enclosing module uses
  it, to indicate that the name is "private" to the module. Conversely, a module-level
  name that another module of the package imports must not include a leading underscore.
  Otherwise, a contributor assuming the leading underscore indicates a module-private
  name would search only the name's enclosing module and miss that import.
* Use a leading underscore to name a "private" module that is not part of the public
  API, so that within the module a module-level name without its own underscore is still
  private to the package. The public names are those that `__all__` lists in
  `true_wkt/__init__.py`.
* A test may import a module-private name to test it directly. So before changing a
  module-private name, search the tests as well as its enclosing module.
* A script under `scripts/` is a module too, so a module-level name that only the script
  uses takes a leading underscore. The exception is `main`, the script's entry point,
  which keeps the bare name that readers look for.

## Tests

* Do not patch, e.g., with `monkeypatch` or `mock.patch`. `parse()` does not perform any
  I/O, and a test varies how it reads ordinates through its `parse_ordinate` parameter.
* Declare a test's data in the test's own body, rather than in a module-level constant
  or a helper that supplies data, so that a reader sees each input next to the assertion
  that checks it. A helper may build structure only.
* Parametrize only a test that already varies over several real cases.
* Assert on a collection itself, rather than on `any()` or `all()` over it, because a
  failure then prints only `assert False`.
* State in a test's docstring the behavior that it guards and the failure that it
  prevents.
