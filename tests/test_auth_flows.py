async def test_forgot_password_then_reset_password_flow(client, email_sender):
    await client.post("/auth/register", json={"email": "reset@example.com", "password": "originalpass1"})

    forgot_response = await client.post("/auth/forgot-password", json={"email": "reset@example.com"})
    assert forgot_response.status_code == 200
    assert len(email_sender.reset_calls) == 1
    sent_to, raw_token = email_sender.reset_calls[0]
    assert sent_to == "reset@example.com"

    reset_response = await client.post("/auth/reset-password", json={
        "token": raw_token,
        "new_password": "brandnewpass1",
    })
    assert reset_response.status_code == 200

    old_login = await client.post("/auth/login", json={"email": "reset@example.com", "password": "originalpass1"})
    assert old_login.status_code == 401

    new_login = await client.post("/auth/login", json={"email": "reset@example.com", "password": "brandnewpass1"})
    assert new_login.status_code == 200


async def test_forgot_password_for_unknown_email_still_returns_200(client, email_sender):
    response = await client.post("/auth/forgot-password", json={"email": "ghost@example.com"})
    assert response.status_code == 200
    assert len(email_sender.reset_calls) == 0


async def test_reset_password_with_invalid_token_returns_400(client):
    response = await client.post("/auth/reset-password", json={
        "token": "not-a-real-token",
        "new_password": "somepassword1",
    })
    assert response.status_code == 400


async def test_reset_password_revokes_existing_refresh_tokens(client, email_sender):
    await client.post("/auth/register", json={"email": "revoke@example.com", "password": "originalpass1"})
    await client.post("/auth/login", json={"email": "revoke@example.com", "password": "originalpass1"})

    await client.post("/auth/forgot-password", json={"email": "revoke@example.com"})
    _, raw_token = email_sender.reset_calls[0]
    await client.post("/auth/reset-password", json={"token": raw_token, "new_password": "newpassword1"})

    refresh_response = await client.post("/auth/refresh-token")
    assert refresh_response.status_code == 401


async def test_refresh_token_without_cookie_returns_401(client):
    response = await client.post("/auth/refresh-token")
    assert response.status_code == 401


async def test_refresh_token_rotates_and_returns_new_access_token(client):
    await client.post("/auth/register", json={"email": "refresh@example.com", "password": "originalpass1"})
    login_response = await client.post("/auth/login", json={"email": "refresh@example.com", "password": "originalpass1"})
    old_refresh_cookie = login_response.cookies["refresh_token"]

    refresh_response = await client.post("/auth/refresh-token")
    assert refresh_response.status_code == 200
    assert "access_token" in refresh_response.json()
    assert refresh_response.cookies["refresh_token"] != old_refresh_cookie


async def test_reusing_old_refresh_token_after_rotation_is_rejected(client):
    await client.post("/auth/register", json={"email": "reuse@example.com", "password": "originalpass1"})
    login_response = await client.post("/auth/login", json={"email": "reuse@example.com", "password": "originalpass1"})
    old_raw_refresh_token = login_response.cookies["refresh_token"]

    await client.post("/auth/refresh-token")  # rotates -- old token is now revoked, not just expired

    client.cookies.set("refresh_token", old_raw_refresh_token)  # simulate replaying a stolen cookie
    replay_response = await client.post("/auth/refresh-token")
    assert replay_response.status_code == 401


async def test_logout_clears_session(client):
    await client.post("/auth/register", json={"email": "logout@example.com", "password": "originalpass1"})
    await client.post("/auth/login", json={"email": "logout@example.com", "password": "originalpass1"})

    logout_response = await client.post("/auth/logout")
    assert logout_response.status_code == 200

    refresh_response = await client.post("/auth/refresh-token")
    assert refresh_response.status_code == 401


async def test_logout_without_any_session_is_still_ok(client):
    response = await client.post("/auth/logout")
    assert response.status_code == 200


async def test_me_requires_authentication(client):
    response = await client.get("/auth/me")
    assert response.status_code == 401


async def test_me_returns_current_user_with_valid_access_token(client):
    await client.post("/auth/register", json={"email": "me@example.com", "password": "originalpass1"})
    login_response = await client.post("/auth/login", json={"email": "me@example.com", "password": "originalpass1"})
    access_token = login_response.json()["access_token"]

    response = await client.get("/auth/me", headers={"Authorization": f"Bearer {access_token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "me@example.com"


async def test_me_rejects_garbage_token(client):
    response = await client.get("/auth/me", headers={"Authorization": "Bearer not-a-real-jwt"})
    assert response.status_code == 401
