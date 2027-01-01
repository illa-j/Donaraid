from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from dataclasses import dataclass

from adapters.container import (
    build_payment_service,
    build_user_service,
    build_wallet_service,
)
from adapters.database import DatabaseManager, session_scope
from adapters.oauth import GoogleIdTokenVerifier, TelegramAuthVerifier
from adapters.payments import (
    close_telegram_stars_payments,
    get_telegram_stars_payments,
)
from adapters.tokens import JwtProvider
from ports.services import (
    GoogleAuthVerifierInterface,
    PaymentProviderInterface,
    PaymentServiceInterface,
    TelegramAuthVerifierInterface,
    UserServiceInterface,
    WalletServiceInterface,
)
from ports.tokens import JwtProviderInterface


@dataclass(frozen=True)
class BotServices:
    user_service: UserServiceInterface
    payment_service: PaymentServiceInterface
    wallet_service: WalletServiceInterface


ServicesScope = Callable[[], AbstractAsyncContextManager[BotServices]]


class BotContainer:
    def __init__(
        self,
        *,
        provider: PaymentProviderInterface | None = None,
        jwt_provider: JwtProviderInterface | None = None,
        telegram_verifier: TelegramAuthVerifierInterface | None = None,
        google_verifier: GoogleAuthVerifierInterface | None = None,
    ) -> None:
        self._owns_provider = provider is None
        self._provider = provider or get_telegram_stars_payments()
        self._jwt_provider = jwt_provider or JwtProvider()
        self._telegram_verifier = telegram_verifier or TelegramAuthVerifier()
        self._google_verifier = google_verifier or GoogleIdTokenVerifier()

    def services_for(self, db: DatabaseManager) -> BotServices:
        return BotServices(
            user_service=build_user_service(
                db,
                self._jwt_provider,
                self._telegram_verifier,
                self._google_verifier,
            ),
            payment_service=build_payment_service(db, self._provider),
            wallet_service=build_wallet_service(db),
        )

    @asynccontextmanager
    async def services_scope(self) -> AsyncIterator[BotServices]:
        async with session_scope() as session:
            yield self.services_for(DatabaseManager(session))

    async def close(self) -> None:
        if self._owns_provider:
            await close_telegram_stars_payments()
        else:
            await self._provider.close()
