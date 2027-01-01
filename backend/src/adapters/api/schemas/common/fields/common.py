from typing import Annotated

from pydantic import Field

BoolField = Annotated[bool, Field(strict=True)]
