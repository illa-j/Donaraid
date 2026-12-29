from enum import StrEnum


class TransactionType(StrEnum):
    TOP_UP = "top_up"
    SPEND = "spend"
    REFUND = "refund"
    BONUS = "bonus"
    ADJUSTMENT = "adjustment"
