"""Normalisation de libellés saisis à la main (noms d'enseignants, intitulés de cours)."""

from __future__ import annotations

import re
import unicodedata

_TITLE_PREFIX = re.compile(r"^(prof(esseur)?|dr|m|mme)\.?\s+")


def normalize_label(value: str) -> str:
    """« Prof. Marie Joseph » et « marie  joseph » donnent la même clé ; idem pour les noms de cours."""
    text = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().casefold()
    text = _TITLE_PREFIX.sub("", text.strip())
    return " ".join(text.split())
