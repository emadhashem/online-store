"""
email_sender.py

Provider-agnostic email sending abstraction.

Everything else in the app (the auth router, background tasks, etc.)
should depend on the `EmailSender` protocol only. Swapping providers
later (SMTP, SendGrid, SES...) means writing one new class here and
changing the dependency wiring -- nothing else in the codebase changes.
"""

from typing import Annotated, Protocol
import logging
from fastapi import Depends

logger = logging.getLogger("email_sender")
logging.basicConfig(level=logging.INFO)


class EmailSender(Protocol):
    """
    Structural interface. Any class with this method signature
    satisfies this protocol -- no inheritance required.
    """

    def send_verification_email(self, to: str, token: str) -> None:
        ...

    def send_password_reset_email(self, to: str, token: str) -> None:
        ...

class ConsoleEmailSender:
    """
    Dev-only sender. Doesn't send real email -- just logs the
    verification link so you can copy/paste it while testing locally.
    """

    def __init__(self, base_url: str = "http://localhost:8000") -> None:
        self.base_url = base_url

    def send_verification_email(self, to: str, token: str) -> None:
        verify_link = f"{self.base_url}/auth/verify-email?token={token}"
        logger.info(
            "\n--- Verification email (console sender) ---\n"
            f"To: {to}\n"
            f"Subject: Verify your email\n"
            f"Link: {verify_link}\n"
            "---------------------------------------------\n"
        )
    
    def send_password_reset_email(self, to: str, token: str) -> None:
        reset_link = f"{self.base_url}/auth/reset-password?token={token}"
        logger.info(
            "\n--- Password reset email (console sender) ---\n"
            f"To: {to}\n"
            f"Subject: Reset your password\n"
            f"Link: {reset_link}\n"
            "-----------------------------------------------\n"
        )


# --- Dependency wiring ---
# FastAPI routes should depend on get_email_sender(), never on
# ConsoleEmailSender directly. This is the one place that decides
# which provider is active.

def get_email_sender() -> EmailSender:
    return ConsoleEmailSender()



email_dependency = Annotated[EmailSender, Depends(get_email_sender)]  # For FastAPI dependency injection