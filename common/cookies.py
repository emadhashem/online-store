from fastapi import Response

# Single source of truth for the refresh-token cookie.
# login AND refresh MUST use these so the browser treats it as ONE cookie
# (cookies are keyed by name + path — any mismatch creates a duplicate).

REFRESH_COOKIE_NAME = "refresh_token"
REFRESH_COOKIE_PATH = "/auth"
REFRESH_COOKIE_MAX_AGE = 7 * 24 * 60 * 60  # 7 days, matches token expiry

# NOTE: dev over http => secure=False. In production (https) set this True.
COOKIE_SECURE = False


def set_refresh_cookie(response: Response, raw_token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=raw_token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=REFRESH_COOKIE_MAX_AGE,
        path=REFRESH_COOKIE_PATH,
    )


def clear_refresh_cookie(response: Response) -> None:
    # Must pass the SAME path so the browser deletes the right cookie.
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,
    )
