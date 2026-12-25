# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Fail unless every copy of ADR-0004's 7-day window has the same number of days.

The window has three homes, which no tool keeps in step: `exclude-newer` in
pyproject.toml, each Dependabot `cooldown` in .github/dependabot.yml, and
`update.cooldown_days` in .pre-commit-config.yaml. The two YAML files are read
with regular expressions, because the standard library cannot parse YAML, and
PyYAML would install from PyPI outside uv.lock.
"""

import pathlib
import re
import sys
import tomllib


def _span_days(span: str) -> int:
    """Return the days in an `exclude-newer` span, which must read "N days".

    A span in another form, e.g., "1 week", cannot be compared with the
    cooldowns, which count days.

    >>> _span_days("7 days")
    7
    >>> _span_days("1 day")
    1
    >>> _span_days("1 week")
    Traceback (most recent call last):
    ...
    ValueError: exclude-newer must read "N days" to match cooldowns; got '1 week'
    """
    if (match := re.fullmatch(r"(\d+) days?", span.strip())) is None:
        message = f'exclude-newer must read "N days" to match cooldowns; got {span!r}'
        raise ValueError(message)

    return int(match[1])


def _dependabot_days(text: str) -> list[int]:
    """Return the cooldown days of Dependabot's ecosystems.

    Each ecosystem without a `cooldown` counts as 3 days, Dependabot's default.
    Counting keys, rather than splitting at each `- package-ecosystem:`, does
    not depend on the order of an ecosystem's keys.

    >>> _dependabot_days('''
    ... updates:
    ...   -   package-ecosystem: uv
    ...       cooldown:
    ...         default-days: 7
    ...   - directory: /
    ...     # A comment that mentions default-days: 7 is not a cooldown.
    ...     package-ecosystem: pre-commit
    ... ''')
    [7, 3]
    """
    ecosystems = re.findall(
        r"^\s*(?:-\s+)?package-ecosystem:", text, flags=re.MULTILINE
    )
    cooldowns = re.findall(r"^\s*default-days:\s*(\d+)", text, flags=re.MULTILINE)

    return [int(days) for days in cooldowns] + [3] * (len(ecosystems) - len(cooldowns))


def _prek_days(text: str) -> list[int]:
    r"""Return each `cooldown_days` in a prek config, or prek's default of 0.

    >>> _prek_days("update:\n  cooldown_days: 7\n")
    [7]
    >>> _prek_days("repos: []\n")
    [0]
    """
    found = re.findall(r"^\s*cooldown_days:\s*(\d+)", text, flags=re.MULTILINE)

    return [int(days) for days in found] or [0]


def main() -> None:
    pyproject = tomllib.loads(pathlib.Path("pyproject.toml").read_text())
    copies = {
        "pyproject.toml exclude-newer": [
            _span_days(pyproject["tool"]["uv"]["exclude-newer"])
        ],
        ".github/dependabot.yml cooldowns": _dependabot_days(
            pathlib.Path(".github/dependabot.yml").read_text()
        ),
        ".pre-commit-config.yaml cooldown_days": _prek_days(
            pathlib.Path(".pre-commit-config.yaml").read_text()
        ),
    }

    if len({days for values in copies.values() for days in values}) != 1:
        listing = "\n".join(f"  {name}: {values}" for name, values in copies.items())
        sys.exit(f"The cooldown windows differ (ADR-0004):\n{listing}")


if __name__ == "__main__":
    main()
