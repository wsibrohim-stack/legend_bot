# -*- coding: utf-8 -*-
"""Ism-familiyani hurmatli ko'rinishga keltirish: har bir so'zning bosh harfi katta."""
from __future__ import annotations

import re


def _cap_piece(piece: str) -> str:
    """Bitta so'z (yoki chiziqchadan keyingi qism)ning bosh harfini katta qiladi."""
    if not piece or not piece[0].isalpha():
        return piece
    return piece[0].upper() + piece[1:].lower()


def format_full_name(name: str | None) -> str:
    """Ism-familiyadagi har bir so'zning bosh harfini katta qiladi.

    "  abdug'aniyev   MUHAMMAD " -> "Abdug'aniyev Muhammad"
    "abdul-aziz karimov"         -> "Abdul-Aziz Karimov"
    "АЛЕКСАНДР иванов"           -> "Александр Иванов"
    """
    raw = re.sub(r"\s+", " ", (name or "").strip())
    if not raw:
        return ""
    words = []
    for word in raw.split(" "):
        words.append("-".join(_cap_piece(part) for part in word.split("-")))
    return " ".join(words)
