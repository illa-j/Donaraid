from datetime import datetime
from typing import Annotated
from uuid import UUID, uuid7

from sqlalchemy import UUID as SAUUID
from sqlalchemy import (
    BigInteger,
    DateTime,
    String,
)
from sqlalchemy.orm import mapped_column

UUID_PRIMARY_KEY = Annotated[
    UUID,
    mapped_column(SAUUID, primary_key=True, default=uuid7),
]
INTEGER_PRIMARY_KEY = Annotated[int, mapped_column(primary_key=True)]
BIGINT = Annotated[int, mapped_column(BigInteger)]
TIMESTAMPTZ = Annotated[datetime, mapped_column(DateTime(timezone=True))]

STRING_8 = Annotated[str, mapped_column(String(8))]
STRING_10 = Annotated[str, mapped_column(String(10))]
STRING_64 = Annotated[str, mapped_column(String(64))]
STRING_100 = Annotated[str, mapped_column(String(100))]
STRING_255 = Annotated[str, mapped_column(String(255))]
STRING_320 = Annotated[str, mapped_column(String(320))]
STRING_500 = Annotated[str, mapped_column(String(500))]
STRING_512 = Annotated[str, mapped_column(String(512))]
STRING_1024 = Annotated[str, mapped_column(String(1024))]
