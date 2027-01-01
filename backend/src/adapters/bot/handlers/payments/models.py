from dataclasses import dataclass


@dataclass(frozen=True)
class BuyPackage:
    credits: int
    stars: int
