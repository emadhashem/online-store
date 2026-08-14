async def test_register_creates_user(client):
    response = await client.post("/auth/register", json={
        "email": "new@example.com",
        "password": "password123",
    })
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "new@example.com"
    assert body["role"] == "user"


async def test_register_rejects_duplicate_email(client):
    payload = {"email": "dup@example.com", "password": "password123"}
    assert (await client.post("/auth/register", json=payload)).status_code == 200
    assert (await client.post("/auth/register", json=payload)).status_code == 400


async def test_register_rejects_short_password(client):
    response = await client.post("/auth/register", json={
        "email": "short@example.com",
        "password": "abc",
    })
    assert response.status_code == 422


async def test_login_with_wrong_password_returns_401(client):
    await client.post("/auth/register", json={"email": "u@example.com", "password": "rightpass1"})
    response = await client.post("/auth/login", json={"email": "u@example.com", "password": "wrongpass"})
    assert response.status_code == 401


async def test_login_success_returns_token_and_sets_refresh_cookie(client):
    await client.post("/auth/register", json={"email": "u2@example.com", "password": "rightpass1"})
    response = await client.post("/auth/login", json={"email": "u2@example.com", "password": "rightpass1"})
    assert response.status_code == 200
    assert "access_token" in response.json()
    assert "refresh_token" in response.cookies
