import json
import ssl
import urllib.error
import urllib.request

from config import WAHA_API_KEY, WAHA_URL

# Internal WAHA instance — skip SSL cert verification
_ssl_ctx = ssl.create_default_context()
_ssl_ctx.check_hostname = False
_ssl_ctx.verify_mode = ssl.CERT_NONE


def send_whatsapp_otp(phone: str, otp: str, session: str) -> tuple[bool, str]:
    """Kirim OTP via WAHA ke nomor WhatsApp.

    Returns (True, "") on success, (False, error_msg) on failure.
    """
    phone_clean = phone.strip().lstrip("+").replace(" ", "").replace("-", "")
    # Convert local Indonesian format (0xxx) to international (62xxx)
    if phone_clean.startswith("0"):
        phone_clean = "62" + phone_clean[1:]
    chat_id = f"{phone_clean}@c.us"
    message = f"\U0001F510 *Kode OTP QRbot*: *{otp}*\n\nBerlaku 5 menit. Jangan bagikan kode ini kepada siapapun."
    payload = json.dumps({
        "session": session,
        "chatId": chat_id,
        "text": message,
    }).encode()
    url = f"{WAHA_URL.rstrip('/')}/api/sendText"
    req = urllib.request.Request(url, data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    if WAHA_API_KEY:
        req.add_header("X-Api-Key", WAHA_API_KEY)
    try:
        with urllib.request.urlopen(req, timeout=10, context=_ssl_ctx):
            return True, ""
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode()
        except Exception:
            pass
        return False, f"WAHA HTTP {e.code}: {body}"
    except Exception as e:
        return False, str(e)
