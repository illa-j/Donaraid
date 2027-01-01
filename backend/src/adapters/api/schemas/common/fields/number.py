from decimal import Decimal
from typing import Annotated

from pydantic import Field

INT32_MIN = -(2**31)
INT32_MAX = 2**31 - 1
BIGINT_MIN = -(2**63)
BIGINT_MAX = 2**63 - 1

Int32Field = Annotated[
    int,
    Field(ge=INT32_MIN, le=INT32_MAX, strict=True),
]
PositiveInt = Annotated[
    int,
    Field(gt=0, le=INT32_MAX, strict=True),
]
NonNegativeInt = Annotated[
    int,
    Field(ge=0, le=INT32_MAX, strict=True),
]
CreditsField = Annotated[
    int,
    Field(gt=0, le=INT32_MAX, strict=True),
]
BigIntField = Annotated[
    int,
    Field(ge=BIGINT_MIN, le=BIGINT_MAX, strict=True),
]
PositiveBigInt = Annotated[
    int,
    Field(gt=0, le=BIGINT_MAX, strict=True),
]
NonNegativeBigInt = Annotated[
    int,
    Field(ge=0, le=BIGINT_MAX, strict=True),
]
AmountField = Annotated[
    Decimal,
    Field(
        gt=0,
        max_digits=18,
        decimal_places=2,
        allow_inf_nan=False,
    ),
]
