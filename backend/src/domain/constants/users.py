from typing import Final

PROFILE_UPDATE_FIELDS: Final[frozenset[str]] = frozenset(
    {"first_name", "last_name", "username", "language_code", "photo_url"}
)
