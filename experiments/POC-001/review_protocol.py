"""Deterministic addressed approval grammar for the active voice frontend."""
import re
import unicodedata

from albert import activation_prefix

VERSION = "1.0"
AFFIRMATIVE = frozenset({
    "si", "confirmo", "si confirmo", "confirmar", "confirma", "si confirma",
    "confirmo el pedido", "si confirmo el pedido", "confirma el pedido",
    "confirmo la operacion", "si confirmo la operacion",
    "adelante", "si adelante", "de acuerdo", "si de acuerdo",
})
RETRY_FRAGMENTS = AFFIRMATIVE | {"s", "confirmado", "si confirma el pedido"}


def addressed_approval(text):
    """Check the complete transcript, never lossy-token-match an affirmative.

    Accept only the registered Spanish phrases after an existing wake prefix.
    Accent variation and ordinary speech punctuation are allowed; questions,
    added words, foreign-script content and arbitrary symbols are not.
    """
    if not isinstance(text, str) or not text or not all(c.isprintable() for c in text):
        return False
    # NFD handles STT accent variation without dropping other scripts/symbols.
    folded = "".join(c for c in unicodedata.normalize("NFD", text.lower())
                     if c not in ("\u0301", "\u0308", "\u0303"))
    # Only a leading exclamation, ordinary separators and terminal punctuation.
    # A question, operator, digit or foreign-script character fails closed.
    folded = folded.strip()
    if not re.fullmatch(r"¡?[a-z]+(?:[ ,]+[a-z]+)*[.!]*", folded):
        return False
    words = re.findall(r"[a-z]+", folded)
    count = activation_prefix(words)
    return bool(count and " ".join(words[count:]) in AFFIRMATIVE)
