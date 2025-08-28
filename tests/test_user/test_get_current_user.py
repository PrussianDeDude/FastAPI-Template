import pytest
from fastapi import status
from httpx import AsyncClient

from src.endpoints.auth.models import AccessTokenResponse
from src.endpoints.user.models import UserModel


@pytest.mark.asyncio(loop_scope="session")
async def test_read_current_user_status_code(
    client: AsyncClient,
    default_user: UserModel,
    default_token: AccessTokenResponse,
) -> None:
    response = await client.get(
        "/user/me/",
        headers={
            "Authorization": f"Bearer {default_token.access_token}",
        },
    )

    data = response.json()
    current_user = UserModel.model_validate(data)

    assert response.status_code == status.HTTP_200_OK
    assert default_user == current_user
