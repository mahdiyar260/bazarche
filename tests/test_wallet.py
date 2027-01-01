from uuid import uuid4
import pytest


def test_ledger(api, user, client):
    data = dict(amount=300, idempotency_key=uuid4().hex)
    api("POST", "wallet/topup", user, data, 201)
    api("POST", "wallet/topup", user, data, 409)
    assert api("GET", "wallet/balance", user)["wallet_balance"] == 300
    assert len(api("GET", "wallet/transactions", user)) == 1

    async def verify():
        from app.db.session import db
        from app.services import wallet_service, user_service
        from app.core.exceptions import AppException

        async with db.get_pool().acquire() as conn:
            uid = user["id"]
            assert (await user_service.get_user_by_id(conn, uid, user))["id"] == uid
            assert await wallet_service.has_sufficient_wallet(conn, uid, 300)
            with pytest.raises(AppException, match="Insufficient"):
                await wallet_service.deduct_balance(conn, uid, 301, uuid4().hex)
            result = await wallet_service.deduct_balance(conn, uid, 30, uuid4().hex)
            assert result["wallet_balance"] == 270

    client.portal.call(verify)
