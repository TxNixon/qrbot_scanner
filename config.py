import os

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

SECRET_TOKEN = os.environ.get("QRBOT_TOKEN", "")
DB_PATH = os.path.join(os.path.dirname(__file__), "scans.db")
BASE_URL = "https://scan.slsby.com"

SYSADMIN_EMAIL = "mail@slsby.com"

# WAHA WhatsApp API
WAHA_URL             = os.environ.get("WAHA_URL", "http://localhost:3000")
WAHA_API_KEY         = os.environ.get("WAHA_API_KEY", "")
WAHA_DEFAULT_SESSION = os.environ.get("WAHA_DEFAULT_SESSION", "session_sl")
