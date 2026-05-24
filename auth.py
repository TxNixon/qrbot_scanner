import random
import secrets
import threading
import time

# ── Session store ─────────────────────────────────────────────────

_session_store: dict = {}
_session_lock = threading.Lock()


def create_session(company_id: int, company_name: str, company_email: str,
                   scan_token: str, is_admin: bool, is_sysadmin: bool = False) -> str:
    token = secrets.token_urlsafe(32)
    with _session_lock:
        _session_store[token] = {
            "company_id": company_id,
            "company_name": company_name,
            "company_email": company_email,
            "scan_token": scan_token,
            "is_admin": is_admin,
            "is_sysadmin": is_sysadmin,
        }
    return token


def get_session(token: str):
    with _session_lock:
        return _session_store.get(token)


def delete_session(token: str) -> None:
    with _session_lock:
        _session_store.pop(token, None)


# ── OTP store ─────────────────────────────────────────────────────
# Keyed by email (lowercase). Each entry:
#   {"otp": "123456", "expires_at": float, "requested_at": float}

_otp_store: dict = {}
_otp_lock = threading.Lock()

OTP_TTL      = 300   # seconds (5 minutes)
OTP_COOLDOWN = 60    # seconds between requests


def create_otp(email: str) -> str | None:
    """Generate a 6-digit OTP for email.

    Returns the OTP string, or None if still within cooldown period.
    """
    now = time.time()
    email = email.lower().strip()
    with _otp_lock:
        existing = _otp_store.get(email)
        if existing and (now - existing.get("requested_at", 0)) < OTP_COOLDOWN:
            return None
        otp = f"{random.randint(0, 999999):06d}"
        _otp_store[email] = {
            "otp": otp,
            "expires_at": now + OTP_TTL,
            "requested_at": now,
        }
    return otp


def verify_otp(email: str, otp_input: str) -> bool:
    """Verify OTP. Returns True on match (and clears it), False otherwise."""
    now = time.time()
    email = email.lower().strip()
    with _otp_lock:
        entry = _otp_store.get(email)
        if not entry:
            return False
        if now > entry["expires_at"]:
            _otp_store.pop(email, None)
            return False
        if secrets.compare_digest(entry["otp"], otp_input.strip()):
            del _otp_store[email]
            return True
        return False
