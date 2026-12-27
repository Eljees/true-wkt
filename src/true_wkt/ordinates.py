"""Parsers for one ordinate, which also say what is wrong with a bad one.

Well-Known Text writes an ordinate as a `<signed numeric literal>` (OGC 06-103r4 Section
7.2.1): digits with an optional decimal point and an optional exponent, and nothing
else. Readers built on C's `strtod`, e.g., GEOS and PostGIS, also accept the words
`"nan"` and `"inf"`, which the standard's grammar does not produce, so whether to accept
them is a choice. Each choice is a function of its own, rather than a flag on one
function.

Python's `float` accepts more than either, without saying so: the underscores of PEP 515
(`1_000`), and any Unicode decimal digit (`١٢`). Each would give an ordinate that the
writer may not have meant, so every parser here checks the text before converting it.
"""

from __future__ import annotations

import re
from collections.abc import Hashable
from dataclasses import dataclass
from typing import Protocol

# Digits can follow the first run of digits only after a decimal point, so a run of
# digits splits in exactly one way. Written as `[0-9]+\.?[0-9]*`, it could split at
# every position, and refusing a long token that is not a number would take time
# quadratic in its length. The text may come from an untrusted source, so that would let
# one long token tie up the process.
_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
# Without ASCII, IGNORECASE also matches letters that `float` raises for, e.g., a
# dotless i (U+0131) as the `i` of `inf`.
_NON_FINITE = re.compile(r"[+-]?(?:nan|inf(?:inity)?)", re.IGNORECASE | re.ASCII)
_UNDERSCORE_BETWEEN_DIGITS = re.compile(r"[0-9]_[0-9]")


@dataclass(frozen=True)
class BadOrdinate:
    """An ordinate that a parser refuses, and why.

    Attributes
    ----------
    detail
        What is wrong, in words for whoever wrote the text, quoting the ordinate.
    """

    detail: str


class OrdinateParser(Hashable, Protocol):
    """A function that parses one ordinate: it returns the value, or why it is not one.

    `parse` refuses an ordinate that contains whitespace without calling it.

    It must be hashable, because `parse` caches what it builds for each ordinate parser.
    Every function is hashable. To use an instance of a dataclass that defines
    `__call__`, freeze the dataclass and give it only hashable fields, e.g., a tuple
    rather than a list.
    """

    def __call__(self, token: str, /) -> float | BadOrdinate: ...


def decimal(token: str) -> float | BadOrdinate:
    """Parse an ordinate, accepting only what the standard's grammar does.

    This is the stricter of the two parsers, and the default. It accepts exactly a
    `<signed numeric literal>` whose decimal point is a period, because the grammar's
    other decimal point, a comma, also separates coordinates. It refuses the words
    `"nan"`, `"inf"`, and `"infinity"`, in any case and with or without a sign, because
    the grammar does not produce them, although other software reads them.

    A literal that is too large for a 64-bit float, e.g., `1e400`, becomes infinity. Its
    text is well formed, so refusing it would judge the value rather than the text, and
    judging values is up to the caller.

    Parameters
    ----------
    token
        One ordinate, as the text gives it, without whitespace.

    Returns
    -------
    ordinate :
        The value, or why the token is not an ordinate.

    Examples
    --------
    >>> decimal("1.5")
    1.5
    >>> decimal("-2")
    -2.0
    >>> decimal("+1")
    1.0
    >>> decimal(".5")
    0.5
    >>> decimal("1.")
    1.0
    >>> decimal("1e3")
    1000.0

    It refuses the words that `decimal_or_non_finite` accepts:

    >>> decimal("nan")
    BadOrdinate(detail="an ordinate must be a finite number; got 'nan'.")

    It also refuses what Python's `float` would read as a number that the writer may not
    have meant:

    >>> decimal("1_000")
    BadOrdinate(detail="an ordinate must not use digit separators; got '1_000'.")
    >>> decimal("١٢")
    BadOrdinate(detail="an ordinate must use only ASCII characters; got '١٢'.")
    """
    if _DECIMAL.fullmatch(token):
        return float(token)

    return BadOrdinate(_diagnose(token))


def decimal_or_non_finite(token: str) -> float | BadOrdinate:
    """Parse an ordinate, also accepting words for values that are not finite.

    The words are `"nan"`, `"inf"`, and `"infinity"`, in any case and with or without a
    sign. GEOS and PostGIS read and write `"nan"` and `"inf"`. Choose this parser to
    accept text that they produce, or `decimal` to accept only what the standard's
    grammar does.

    Parameters
    ----------
    token
        One ordinate, as the text gives it, without whitespace.

    Returns
    -------
    ordinate :
        The value, or why the token is not an ordinate.

    Examples
    --------
    >>> decimal_or_non_finite("1.5")
    1.5
    >>> decimal_or_non_finite("nan")
    nan
    >>> decimal_or_non_finite("-Infinity")
    -inf

    It refuses everything else that `decimal` refuses:

    >>> decimal_or_non_finite("1_000")
    BadOrdinate(detail="an ordinate must not use digit separators; got '1_000'.")
    """
    if _DECIMAL.fullmatch(token) or _NON_FINITE.fullmatch(token):
        return float(token)

    return BadOrdinate(_diagnose(token))


def _diagnose(token: str) -> str:
    """Say what is wrong with an ordinate that a parser refuses.

    The checks run from the most specific to the least, so a token gets the most
    specific explanation that fits it. The explanation quotes the whole token, because
    the grammar passes on everything between two delimiters as one token.

    Parameters
    ----------
    token
        The ordinate that the parser refused, as the text gives it.

    Returns
    -------
    detail :
        The explanation, which quotes the token and ends in a period.

    Examples
    --------
    >>> _diagnose("nan")
    "an ordinate must be a finite number; got 'nan'."
    >>> _diagnose("12;5")
    "an ordinate must be a number; got '12;5'."
    """
    if _NON_FINITE.fullmatch(token):
        return f"an ordinate must be a finite number; got {token!r}."

    if _UNDERSCORE_BETWEEN_DIGITS.search(token):
        return f"an ordinate must not use digit separators; got {token!r}."

    if not token.isascii():
        return f"an ordinate must use only ASCII characters; got {token!r}."

    return f"an ordinate must be a number; got {token!r}."
