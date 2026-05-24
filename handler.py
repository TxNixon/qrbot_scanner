import json
import os
import secrets
from datetime import datetime
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

from config import BASE_URL, WAHA_DEFAULT_SESSION, SYSADMIN_EMAIL
from auth import create_session, get_session, delete_session, create_otp, verify_otp, OTP_COOLDOWN
from waha import send_whatsapp_otp
from database import (
    db_fetch, db_users, db_insert, db_clear, db_delete_ids,
    db_company_count, db_get_company_by_email, db_get_company_by_token,
    db_create_company, db_list_companies, db_delete_company,
)

_TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "templates")
_STATIC_DIR   = os.path.join(os.path.dirname(__file__), "static")

_STATIC_MIME = {
    ".css": "text/css",
    ".js":  "application/javascript",
}

_ERROR_MISSING_FIELDS = (
    '<div class="error-box">'
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">'
    '<circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/>'
    '<line x1="12" y1="16" x2="12.01" y2="16"/></svg>'
    'Semua field wajib diisi.</div>'
)


def _load_template(name: str) -> str:
    with open(os.path.join(_TEMPLATE_DIR, name), "r", encoding="utf-8") as f:
        return f.read()


def _render_login(mode: str, error: str = "") -> bytes:
    """mode = 'login' | 'setup'"""
    is_setup = mode == "setup"
    return _load_template("login.html").replace(
        "__HIDE_SETUP__", "" if is_setup else "hidden"
    ).replace(
        "__HIDE_LOGIN__", "hidden" if is_setup else ""
    ).replace(
        "__ERROR__", error
    ).encode()


class Handler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        pass

    # ── Helpers ──────────────────────────────────────────────────────

    def _respond(self, code: int, ctype: str, body: bytes) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _redirect(self, location: str) -> None:
        self.send_response(302)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _get_cookie_token(self) -> str:
        for part in self.headers.get("Cookie", "").split(";"):
            k, _, v = part.strip().partition("=")
            if k.strip() == "session":
                return v.strip()
        return ""

    def _get_session(self):
        token = self._get_cookie_token()
        return get_session(token) if token else None

    def _require_auth(self):
        session = self._get_session()
        if not session:
            self._redirect("/login")
            return None
        return session

    def _require_admin(self):
        session = self._get_session()
        if not session:
            self._redirect("/login")
            return None
        if not session.get("is_admin"):
            self._respond(403, "text/plain", b"Forbidden")
            return None
        return session

    def _require_sysadmin(self):
        session = self._get_session()
        if not session:
            self._redirect("/login")
            return None
        if not session.get("is_sysadmin"):
            self._respond(403, "application/json",
                          json.dumps({"error": "Akses ditolak"}).encode())
            return None
        return session

    def _set_session_cookie(self, token: str) -> None:
        self.send_header("Set-Cookie", f"session={token}; HttpOnly; SameSite=Lax; Path=/")

    def _clear_session_cookie(self) -> None:
        self.send_header("Set-Cookie", "session=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0")

    # ── GET ──────────────────────────────────────────────────────────

    def do_GET(self):
        parsed = urlparse(self.path)
        path   = parsed.path
        query  = parse_qs(parsed.query)

        # ── Auth pages ────────────────────────────────────────────
        if path in ("/login", "/setup"):
            if self._get_session():
                self._redirect("/")
                return
            mode = "setup" if path == "/setup" else "login"
            self._respond(200, "text/html", _render_login(mode))

        elif path == "/logout":
            token = self._get_cookie_token()
            if token:
                delete_session(token)
            self.send_response(302)
            self.send_header("Location", "/login")
            self._clear_session_cookie()
            self.send_header("Content-Length", "0")
            self.end_headers()

        # ── Dashboard ─────────────────────────────────────────────
        elif path == "/":
            session = self._require_auth()
            if not session:
                return
            admin_link = (
                '<a href="/admin" class="text-xs text-sky-500 hover:text-sky-400 transition-colors">Admin Panel</a>'
                if session["is_admin"] else ""
            )
            html = _load_template("dashboard.html").replace(
                "__ENDPOINT_URL__",
                f"{BASE_URL}/scan?token={session['scan_token']}&user={{nama}}"
            ).replace(
                "__COMPANY_NAME__", session["company_name"]
            ).replace(
                "__ADMIN_LINK__", admin_link
            )
            self._respond(200, "text/html", html.encode())

        # ── Scans API ─────────────────────────────────────────────
        elif path == "/scans":
            session = self._require_auth()
            if not session:
                return
            user       = query.get("user", [None])[0]
            company_id = session["company_id"]
            scans      = db_fetch(user=user, company_id=company_id)
            all_scans  = db_fetch(company_id=company_id)
            users      = db_users(company_id=company_id)
            payload    = json.dumps({"scans": scans, "total": len(all_scans), "users": users})
            self._respond(200, "application/json", payload.encode())

        # ── Export CSV ────────────────────────────────────────────
        elif path == "/export":
            session = self._require_auth()
            if not session:
                return
            user       = query.get("user", [None])[0]
            company_id = session["company_id"]
            scans      = db_fetch(user=user, company_id=company_id)
            lines = ["no,user,code,format,timestamp"]
            for i, s in enumerate(scans, 1):
                lines.append(f"{i},{s['user']},{s['code']},{s['format']},{s['timestamp']}")
            csv_data = "\n".join(lines).encode("utf-8")
            fname = f"scans_{user}.csv" if user else "scans_all.csv"
            self.send_response(200)
            self.send_header("Content-Type", "text/csv")
            self.send_header("Content-Disposition", f"attachment; filename={fname}")
            self.send_header("Content-Length", str(len(csv_data)))
            self.end_headers()
            self.wfile.write(csv_data)

        # ── Admin panel ───────────────────────────────────────────
        elif path == "/admin":
            session = self._require_admin()
            if not session:
                return
            html = _load_template("admin.html").replace(
                "__COMPANY_NAME__", session["company_name"]
            ).replace(
                "__HIDE_CREATE_FORM__", "" if session.get("is_sysadmin") else "hidden"
            )
            self._respond(200, "text/html", html.encode())

        elif path == "/admin/companies":
            session = self._require_admin()
            if not session:
                return
            self._respond(200, "application/json", json.dumps(db_list_companies()).encode())

        # ── Static files ──────────────────────────────────────────
        elif path.startswith("/static/"):
            filename = path[len("/static/"):]
            filepath = os.path.join(_STATIC_DIR, filename)
            if not os.path.isfile(filepath):
                self._respond(404, "text/plain", b"Not found")
                return
            ext   = os.path.splitext(filename)[1]
            ctype = _STATIC_MIME.get(ext, "application/octet-stream")
            with open(filepath, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "public, max-age=86400")
            self.end_headers()
            self.wfile.write(data)

        elif path == "/favicon.ico":
            self._respond(204, "text/plain", b"")

        else:
            self._respond(404, "text/plain", b"Not found")

    # ── POST ─────────────────────────────────────────────────────────

    def do_POST(self):
        parsed = urlparse(self.path)
        path   = parsed.path
        query  = parse_qs(parsed.query)

        length = int(self.headers.get("Content-Length", 0))
        body   = self.rfile.read(length).decode("utf-8")
        params = parse_qs(body)

        # ── OTP: request ──────────────────────────────────────────
        if path == "/auth/request-otp":
            email = params.get("email", [""])[0].strip().lower()
            if not email:
                self._respond(400, "application/json",
                              json.dumps({"error": "Email wajib diisi"}).encode())
                return
            company = db_get_company_by_email(email)
            if not company:
                self._respond(404, "application/json",
                              json.dumps({"error": "Email tidak terdaftar"}).encode())
                return
            otp = create_otp(email)
            if otp is None:
                self._respond(429, "application/json",
                              json.dumps({"error": f"Tunggu {OTP_COOLDOWN} detik sebelum minta OTP lagi"}).encode())
                return
            phone        = company.get("phone", "")
            waha_session = company.get("waha_session") or WAHA_DEFAULT_SESSION
            ok, err = send_whatsapp_otp(phone, otp, waha_session)
            if not ok:
                self._respond(500, "application/json",
                              json.dumps({"error": f"Gagal kirim OTP: {err}"}).encode())
                return
            self._respond(200, "application/json", json.dumps({"ok": True}).encode())

        # ── OTP: verify → create session ──────────────────────────
        elif path == "/auth/verify-otp":
            email     = params.get("email", [""])[0].strip().lower()
            otp_input = params.get("otp", [""])[0].strip()
            if not email or not otp_input:
                self._respond(400, "application/json",
                              json.dumps({"error": "Email dan OTP wajib diisi"}).encode())
                return
            if not verify_otp(email, otp_input):
                self._respond(401, "application/json",
                              json.dumps({"error": "OTP salah atau sudah kadaluarsa"}).encode())
                return
            company = db_get_company_by_email(email)
            if not company:
                self._respond(404, "application/json",
                              json.dumps({"error": "Company tidak ditemukan"}).encode())
                return
            token = create_session(
                company["id"], company["name"], company["email"],
                company["scan_token"], bool(company["is_admin"]),
                is_sysadmin=(company["email"] == SYSADMIN_EMAIL)
            )
            resp = json.dumps({"ok": True, "redirect": "/"}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp)))
            self._set_session_cookie(token)
            self.end_headers()
            self.wfile.write(resp)

        # ── First-run setup / self-registration ──────────────────
        elif path == "/setup":
            name         = params.get("name", [""])[0].strip()
            email        = params.get("email", [""])[0].strip().lower()
            phone        = params.get("phone", [""])[0].strip()
            if not name or not email or not phone:
                self._respond(400, "text/html", _render_login("setup", _ERROR_MISSING_FIELDS))
                return
            # Sysadmin gets is_admin=1; regular self-registrations get is_admin=0
            is_admin_flag = 1 if email == SYSADMIN_EMAIL else 0
            scan_token = secrets.token_urlsafe(16)
            try:
                company_id = db_create_company(name, email, phone, scan_token, is_admin=is_admin_flag)
            except Exception:
                err = (
                    '<div class="error-box">'
                    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">'
                    '<circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/>'
                    '<line x1="12" y1="16" x2="12.01" y2="16"/></svg>'
                    'Email sudah terdaftar.</div>'
                )
                self._respond(409, "text/html", _render_login("setup", err))
                return
            token = create_session(company_id, name, email, scan_token, bool(is_admin_flag),
                                   is_sysadmin=(email == SYSADMIN_EMAIL))
            self.send_response(302)
            self.send_header("Location", "/")
            self._set_session_cookie(token)
            self.send_header("Content-Length", "0")
            self.end_headers()

        # ── Scan receiver (called by QRbot iPhone app) ────────────
        elif path == "/scan":
            scan_token = query.get("token", [""])[0]
            company    = db_get_company_by_token(scan_token)
            if not company:
                self._respond(401, "text/plain", b"Unauthorized")
                return
            code = params.get("code", [""])[0]
            fmt  = params.get("format", ["unknown"])[0]
            user = query.get("user", ["unknown"])[0]
            if code:
                db_insert(user, code, fmt, datetime.now().isoformat(), company["id"])
                print(f"  SCAN  [{fmt.upper():12s}]  company={company['name']}  user={user}  {code}")
                self.send_response(200)
                self.send_header("Custom-Message", "OK - Scan diterima")
                self.send_header("Custom-Time", "2")
                self.end_headers()
                self.wfile.write(b"OK")
            else:
                self._respond(400, "text/plain", b"Missing code")

        # ── Clear scans ───────────────────────────────────────────
        elif path == "/clear":
            session = self._require_auth()
            if not session:
                return
            user = query.get("user", [None])[0]
            db_clear(user=user, company_id=session["company_id"])
            self._respond(200, "text/plain", b"Cleared")

        # ── Delete selected rows ──────────────────────────────────
        elif path == "/delete":
            session = self._require_auth()
            if not session:
                return
            raw_ids = params.get("ids", [""])[0]
            ids = [int(i) for i in raw_ids.split(",") if i.strip().isdigit()]
            if ids:
                db_delete_ids(ids, company_id=session["company_id"])
            self._respond(200, "text/plain", b"Deleted")

        # ── Admin: create company ─────────────────────────────────
        elif path == "/admin/companies":
            session = self._require_sysadmin()
            if not session:
                return
            name         = params.get("name", [""])[0].strip()
            email        = params.get("email", [""])[0].strip().lower()
            phone        = params.get("phone", [""])[0].strip()
            if not name or not email or not phone:
                self._respond(400, "application/json",
                              json.dumps({"error": "Nama, email, dan no. WhatsApp wajib diisi"}).encode())
                return
            scan_token = secrets.token_urlsafe(16)
            try:
                company_id = db_create_company(name, email, phone, scan_token)
                self._respond(200, "application/json",
                              json.dumps({"id": company_id, "scan_token": scan_token}).encode())
            except Exception:
                self._respond(409, "application/json",
                              json.dumps({"error": "Email sudah digunakan"}).encode())

        # ── Admin: delete company ─────────────────────────────────
        elif path == "/admin/companies/delete":
            session = self._require_admin()
            if not session:
                return
            company_id_str = params.get("id", [""])[0]
            if not company_id_str.isdigit():
                self._respond(400, "application/json",
                              json.dumps({"error": "Invalid id"}).encode())
                return
            company_id = int(company_id_str)
            if company_id == session["company_id"]:
                self._respond(400, "application/json",
                              json.dumps({"error": "Tidak bisa menghapus akun sendiri"}).encode())
                return
            db_delete_company(company_id)
            self._respond(200, "application/json", b'{"ok": true}')

        else:
            self._respond(404, "text/plain", b"Not found")
