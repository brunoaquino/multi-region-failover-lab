"""Reject the slide this repository exists to refuse."""

from __future__ import annotations

import re


class VanityError(ValueError):
    """The text claims a multi-region fairy tale."""


_ACTIVE_ACTIVE_30S = re.compile(
    r"active[\s-]*active.{0,40}30\s*-?\s*(second|sec|s)\b.{0,20}\brto\b"
    r"|"
    r"\brto\b.{0,20}30\s*-?\s*(second|sec|s).{0,40}active[\s-]*active",
    re.IGNORECASE,
)

_NEGATION = re.compile(
    r"\b(no|not|never|without|refuse|reject|forbidden|fairy[ -]?tale)\b",
    re.IGNORECASE,
)


def reject_fairy_tale(text: str) -> None:
    """Raise if the text advertises active-active with a 30-second RTO.

    Honest refusals ("no active-active with 30s RTO") are allowed.
    """
    if not _ACTIVE_ACTIVE_30S.search(text):
        return
    if _NEGATION.search(text):
        return
    raise VanityError(
        "active-active with a 30-second RTO is the claim this lab refuses"
    )
