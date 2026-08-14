import secrets
import hashlib

class TokenUtils:
    @staticmethod
    def generate_secure_token() -> str:
        return secrets.token_urlsafe(32)

    @staticmethod
    def hash_token(raw: str) -> str:
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()