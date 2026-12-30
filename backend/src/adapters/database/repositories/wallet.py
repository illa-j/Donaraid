from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from adapters.database.models import TransactionModel, WalletModel
from adapters.database.repositories import CrudRepository
from domain.entities import Transaction, Wallet
from domain.enums import TransactionType
from domain.exceptions import (
    DatabaseError,
    InsufficientBalanceError,
    NotFoundError,
    ValidationError,
)
from domain.validators import NumberValidator
from ports.repositories import WalletRepositoryInterface

_BIGINT_MAX = 2**63 - 1


class WalletRepository(CrudRepository[WalletModel, Wallet], WalletRepositoryInterface):
    model_class = WalletModel
    entity_class = Wallet

    async def get_by_user_id(self, user_id: UUID) -> Wallet | None:
        try:
            model = await self.db.scalar(
                select(WalletModel).where(WalletModel.user_id == user_id)
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find wallet by user id", cause=e) from e

    async def get_by_user_id_for_update(self, user_id: UUID) -> Wallet | None:
        try:
            model = await self.db.scalar(
                select(WalletModel)
                .where(WalletModel.user_id == user_id)
                .with_for_update()
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to lock wallet by user id", cause=e) from e

    async def credit(
        self,
        user_id: UUID,
        amount: int,
        *,
        type: TransactionType = TransactionType.TOP_UP,
        description: str | None = None,
        payment_id: UUID | None = None,
        generation_id: UUID | None = None,
    ) -> Transaction:
        amount = int(
            NumberValidator.validate_number("amount", amount, gt=0, le=_BIGINT_MAX)
        )
        if type is TransactionType.SPEND:
            raise ValidationError("type", "cannot be spend for a credit operation")
        try:
            wallet = await self._get_wallet_for_update(user_id)
            if wallet.balance + amount > _BIGINT_MAX:
                raise ValidationError("amount", "Balance would overflow")
            wallet.balance = wallet.balance + amount
            transaction = TransactionModel(
                wallet_id=wallet.id,
                type=type,
                amount=amount,
                balance_after=wallet.balance,
                description=description,
                payment_id=payment_id,
                generation_id=generation_id,
            )
            self.db.add(transaction)
            await self.db.flush()
            return transaction.to_entity()
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to credit wallet", cause=e) from e

    async def debit(
        self,
        user_id: UUID,
        amount: int,
        *,
        type: TransactionType = TransactionType.SPEND,
        description: str | None = None,
        payment_id: UUID | None = None,
        generation_id: UUID | None = None,
    ) -> Transaction:
        amount = int(
            NumberValidator.validate_number("amount", amount, gt=0, le=_BIGINT_MAX)
        )
        if type not in (TransactionType.SPEND, TransactionType.ADJUSTMENT):
            raise ValidationError("type", "debit type must be spend or adjustment")
        try:
            wallet = await self._get_wallet_for_update(user_id)
            if wallet.balance < amount:
                raise InsufficientBalanceError()
            wallet.balance = wallet.balance - amount
            transaction = TransactionModel(
                wallet_id=wallet.id,
                type=type,
                amount=-amount,
                balance_after=wallet.balance,
                description=description,
                payment_id=payment_id,
                generation_id=generation_id,
            )
            self.db.add(transaction)
            await self.db.flush()
            return transaction.to_entity()
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to debit wallet", cause=e) from e

    async def _get_wallet_for_update(self, user_id: UUID) -> WalletModel:
        wallet = await self.db.scalar(
            select(WalletModel).where(WalletModel.user_id == user_id).with_for_update()
        )
        if wallet is None:
            raise NotFoundError("Wallet not found")
        return wallet
