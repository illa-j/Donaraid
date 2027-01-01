def optional_url(value: object) -> str | None:
    return value if isinstance(value, str) and value.strip() else None


def optional_int(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float) and value >= 0:
        return int(value)
    return None


def optional_dict(value: object) -> dict[str, object]:
    return value if isinstance(value, dict) else {}


def optional_list(value: object) -> list[object] | None:
    return value if isinstance(value, list) else None
