import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from adapters.api.main import API_PREFIX
from adapters.database.repositories import WalletRepository


async def test_user_wallet_and_transactions_endpoints(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    login_user,
) -> None:
    alice_cookies, alice_id = await login_user(5101, "Alice")
    bob_cookies, _ = await login_user(5102, "Bob")

    wallet_response = await client.get(
        f"{API_PREFIX}/users/me/wallet", cookies=alice_cookies
    )
    assert wallet_response.status_code == 200
    assert wallet_response.json()["balance"] == 0
    assert wallet_response.json()["user_id"] == alice_id

    wallets = WalletRepository(db_session)
    await wallets.credit(alice_id, 100, description="Top up")
    await wallets.debit(alice_id, 30, description="Spend")
    await db_session.commit()

    wallet_response = await client.get(
        f"{API_PREFIX}/users/me/wallet", cookies=alice_cookies
    )
    assert wallet_response.json()["balance"] == 70

    transactions = await client.get(
        f"{API_PREFIX}/users/me/transactions", cookies=alice_cookies
    )
    assert transactions.status_code == 200
    assert len(transactions.json()) == 2
    assert transactions.json()[0]["type"] == "spend"
    assert transactions.json()[1]["type"] == "top_up"

    filtered = await client.get(
        f"{API_PREFIX}/users/me/transactions",
        cookies=alice_cookies,
        params={"type": "top_up"},
    )
    assert filtered.status_code == 200
    assert [item["type"] for item in filtered.json()] == ["top_up"]

    count = await client.get(
        f"{API_PREFIX}/users/me/transactions/count",
        cookies=alice_cookies,
    )
    assert count.status_code == 200
    assert count.json() == 2
    filtered_count = await client.get(
        f"{API_PREFIX}/users/me/transactions/count",
        cookies=alice_cookies,
        params={"type": "spend"},
    )
    assert filtered_count.json() == 1

    bob_wallet = await client.get(
        f"{API_PREFIX}/users/me/wallet", cookies=bob_cookies
    )
    assert bob_wallet.status_code == 200
    assert bob_wallet.json()["balance"] == 0
    bob_transactions = await client.get(
        f"{API_PREFIX}/users/me/transactions", cookies=bob_cookies
    )
    assert bob_transactions.json() == []
    assert (
        await client.get(f"{API_PREFIX}/users/me/wallet")
    ).status_code == 401
