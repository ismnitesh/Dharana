"""Deterministic masking for untrusted episode fields."""

import math
import re
from collections import Counter

# A truncated private key is sensitive through the end of the input.
_PEM = (
    r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----"
    r"[\s\S]*?(?:-----END (?:[A-Z0-9]+ )*PRIVATE KEY-----|\Z)"
)
_CREDENTIAL = (
    r"password|passwd|secret(?:[_-]?(?:access[_-]?)?key)?|api[_-]?key|token|"
    r"private[_-]?key|authorization|access[_-]?key"
)
_ASSIGNMENT = re.compile(
    rf"""(?i)(?P<label>\b(?P<name>[\w.-]{{0,100}}?(?:{_CREDENTIAL}|key|credential))"""
    r"""['"]?[ \t]*[:=][ \t]*)"""
    r"""(?P<value>"(?:\\.|[^"\\])*(?:"|\Z)|'(?:\\.|[^'\\])*(?:'|\Z)"""
    r"""|(?:Bearer|Basic)[ \t]+\S+|\S+)"""
)
_INLINE = re.compile(
    r"(?P<AWS>(?:AKIA|ASIA)[A-Z0-9]{16})"
    r"|(?P<GITHUB>(?:gh[pousr]_|github_pat_)[\w-]{16,})"
    r"|(?P<API_KEY>sk-[\w-]{16,}|AIza[\w-]{30,})"
    r"|(?P<BEARER>(?i:\bBearer)[ \t]+[^\s,;\"']+)"
    r"|(?P<JWT>eyJ[\w-]*\.[\w-]+\.[\w-]+)"
)


def _high_entropy(value: str) -> bool:
    if len(value) < 16:
        return False
    probabilities = (n / len(value) for n in Counter(value).values())
    return -sum(p * math.log2(p) for p in probabilities) >= 3.5


def redact(text: str) -> tuple[str, int]:
    """Return masked text and the number of replacements without logging input."""
    text, count = re.subn(_PEM, "[REDACTED:PRIVATE_KEY]", text)

    def assignment(match: re.Match[str]) -> str:
        nonlocal count
        value = match["value"].strip("\"'")
        if re.fullmatch(r"\[REDACTED:[A-Z_]+\]", value):
            return match[0]
        # Mask the whole wrapper when its value contains another assignment.
        if _ASSIGNMENT.search(value) or re.search(
            rf"(?i)(?:{_CREDENTIAL})$", match["name"]
        ):
            category = "CREDENTIAL"
        elif _high_entropy(value):
            category = "HIGH_ENTROPY"
        else:
            return match[0]
        count += 1
        raw = match["value"]
        quote = raw[0] if raw[0] in {"'", '"'} and raw[-1] == raw[0] else ""
        return f"{match['label']}{quote}[REDACTED:{category}]{quote}"

    text = _ASSIGNMENT.sub(assignment, text)
    masked, inline = _INLINE.subn(lambda m: f"[REDACTED:{m.lastgroup}]", text)
    return masked, count + inline
