import re


def name_from_prompt(prompt: str | None, fallback: str, limit: int = 44) -> str:
    raw = (prompt or "").strip()
    first = re.split(r"[.!?\n]", raw, maxsplit=1)[0].strip()
    base = first or fallback
    if len(base) <= limit:
        return base
    return f"{base[: limit - 1].rstrip()}…"


def optional_url(value: object) -> str | None:
    return value if isinstance(value, str) and value.strip() else None


def optional_int(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float) and value >= 0:
        return int(value)
    return None
