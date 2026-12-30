import logging
from uuid import UUID

from domain.entities import Wallet
from domain.enums import TransactionType
from domain.exceptions import NotFoundError, ValidationError
from domain.services import ReadOnlyCrudService
from ports.repositories import WalletRepositoryInterface
from ports.services import WalletServiceInterface

logger = logging.getLogger(__name__)


class WalletService(ReadOnlyCrudService[Wallet], WalletServiceInterface):
    repository: WalletRepositoryInterface

    async def get_for_user(self, user_id: UUID) -> Wallet:
        wallet = await self.repository.get_by_user_id(user_id)
        if wallet is None:
            raise NotFoundError("Wallet not found")
        return wallet

    async def adjust_balance(
        self,
        user_id: UUID,
        amount: int,
        *,
        reason: str,
        actor_id: UUID | None = None,
    ) -> Wallet:
        if amount == 0:
            raise ValidationError("amount", "Adjustment amount cannot be zero")
        cleaned_reason = reason.strip()
        if not cleaned_reason:
            raise ValidationError("reason", "Adjustment reason is required")
        description = f"Admin adjustment: {cleaned_reason}"
        if actor_id is not None:
            description = f"Admin adjustment by {actor_id}: {cleaned_reason}"
        try:
            if amount > 0:
                await self.repository.credit(
                    user_id,
                    amount,
                    type=TransactionType.ADJUSTMENT,
                    description=description,
                )
            else:
                await self.repository.debit(
                    user_id,
                    -amount,
                    type=TransactionType.ADJUSTMENT,
                    description=description,
                )
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise
        logger.info(
            "Wallet adjusted user=%s amount=%d actor=%s",
            user_id,
            amount,
            actor_id,
        )
        return await self.get_for_user(user_id)
