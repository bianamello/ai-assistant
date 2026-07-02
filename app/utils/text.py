"""Normalização textual simples."""

import unicodedata
from typing import Iterable


def normalize_text(value: str) -> str:
    """Converte o texto para minúsculas sem acentos."""
    normalized = unicodedata.normalize("NFKD", value)
    without_accents = "".join(
        character for character in normalized if not unicodedata.combining(character)
    )
    return without_accents.lower()


def contains_any_phrase(text: str, phrases: Iterable[str]) -> bool:
    """Retorna True quando ao menos uma frase é encontrada no texto."""
    normalized_text = normalize_text(text)
    for phrase in phrases:
        if normalize_text(phrase) in normalized_text:
            return True
    return False
