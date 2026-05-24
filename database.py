import sqlite3
import threading
from datetime import datetime

from config import DB_PATH

db_lock = threading.Lock()


def init_db():
    with db_lock:
        con = sqlite3.connect(DB_PATH)
        con.execute("""
            CREATE TABLE IF NOT EXISTS companies (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT    NOT NULL,
                username      TEXT    NOT NULL UNIQUE,
                password_hash TEXT    NOT NULL,
                scan_token    TEXT    NOT NULL UNIQUE,
                is_admin      INTEGER NOT NULL DEFAULT 0,
                created_at    TEXT    NOT NULL
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS scans (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id INTEGER REFERENCES companies(id),
                user       TEXT    NOT NULL DEFAULT 'unknown',
                code       TEXT    NOT NULL,
                format     TEXT    NOT NULL DEFAULT 'unknown',
                timestamp  TEXT    NOT NULL
            )
        """)
        # Migrations
        for migration in [
            "ALTER TABLE scans ADD COLUMN company_id INTEGER REFERENCES companies(id)",
            "ALTER TABLE companies ADD COLUMN email TEXT NOT NULL DEFAULT ''",
            "ALTER TABLE companies ADD COLUMN phone TEXT NOT NULL DEFAULT ''",
            "ALTER TABLE companies ADD COLUMN waha_session TEXT NOT NULL DEFAULT ''",
        ]:
            try:
                con.execute(migration)
            except sqlite3.OperationalError:
                pass  # column already exists
        con.commit()
        con.close()


# ── Company helpers ───────────────────────────────────────────────

def db_company_count() -> int:
    with db_lock:
        con = sqlite3.connect(DB_PATH)
        count = con.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
        con.close()
        return count


def db_get_company_by_username(username: str):
    with db_lock:
        con = sqlite3.connect(DB_PATH)
        con.row_factory = sqlite3.Row
        row = con.execute(
            "SELECT * FROM companies WHERE username = ?", (username,)
        ).fetchone()
        con.close()
        return dict(row) if row else None


def db_get_company_by_email(email: str):
    with db_lock:
        con = sqlite3.connect(DB_PATH)
        con.row_factory = sqlite3.Row
        row = con.execute(
            "SELECT * FROM companies WHERE LOWER(email) = LOWER(?)", (email.strip(),)
        ).fetchone()
        con.close()
        return dict(row) if row else None


def db_get_company_by_token(scan_token: str):
    with db_lock:
        con = sqlite3.connect(DB_PATH)
        con.row_factory = sqlite3.Row
        row = con.execute(
            "SELECT * FROM companies WHERE scan_token = ?", (scan_token,)
        ).fetchone()
        con.close()
        return dict(row) if row else None


def db_create_company(name: str, email: str, phone: str, scan_token: str,
                      is_admin: int = 0, waha_session: str = "") -> int:
    with db_lock:
        con = sqlite3.connect(DB_PATH)
        cur = con.execute(
            "INSERT INTO companies (name, username, email, phone, waha_session, "
            "password_hash, scan_token, is_admin, created_at) "
            "VALUES (?, ?, ?, ?, ?, '', ?, ?, ?)",
            (name, email.lower().strip(), email.lower().strip(), phone.strip(),
             waha_session.strip(), scan_token, is_admin, datetime.now().isoformat())
        )
        company_id = cur.lastrowid
        con.commit()
        con.close()
        return company_id


def db_update_company_settings(company_id: int, name: str, phone: str,
                               waha_session: str) -> None:
    with db_lock:
        con = sqlite3.connect(DB_PATH)
        con.execute(
            "UPDATE companies SET name = ?, phone = ?, waha_session = ? WHERE id = ?",
            (name.strip(), phone.strip(), waha_session.strip(), company_id)
        )
        con.commit()
        con.close()


def db_list_companies() -> list:
    with db_lock:
        con = sqlite3.connect(DB_PATH)
        con.row_factory = sqlite3.Row
        rows = con.execute(
            "SELECT id, name, email, phone, waha_session, scan_token, is_admin, created_at "
            "FROM companies ORDER BY id ASC"
        ).fetchall()
        con.close()
        return [dict(r) for r in rows]


def db_delete_company(company_id: int) -> None:
    with db_lock:
        con = sqlite3.connect(DB_PATH)
        con.execute("DELETE FROM scans WHERE company_id = ?", (company_id,))
        con.execute("DELETE FROM companies WHERE id = ?", (company_id,))
        con.commit()
        con.close()




# ── Scan helpers ──────────────────────────────────────────────────

def db_insert(user: str, code: str, fmt: str, timestamp: str, company_id: int) -> None:
    with db_lock:
        con = sqlite3.connect(DB_PATH)
        con.execute(
            "INSERT INTO scans (company_id, user, code, format, timestamp) VALUES (?, ?, ?, ?, ?)",
            (company_id, user, code, fmt, timestamp)
        )
        con.commit()
        con.close()


def db_fetch(user=None, company_id=None) -> list:
    with db_lock:
        con = sqlite3.connect(DB_PATH)
        con.row_factory = sqlite3.Row
        conditions, params = [], []
        if company_id is not None:
            conditions.append("company_id = ?")
            params.append(company_id)
        if user:
            conditions.append("user = ?")
            params.append(user)
        where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
        rows = con.execute(
            f"SELECT * FROM scans {where} ORDER BY id ASC", params
        ).fetchall()
        con.close()
        return [dict(r) for r in rows]


def db_users(company_id=None) -> list:
    with db_lock:
        con = sqlite3.connect(DB_PATH)
        if company_id is not None:
            rows = con.execute(
                "SELECT DISTINCT user FROM scans WHERE company_id = ? ORDER BY user ASC",
                (company_id,)
            ).fetchall()
        else:
            rows = con.execute(
                "SELECT DISTINCT user FROM scans ORDER BY user ASC"
            ).fetchall()
        con.close()
        return [r[0] for r in rows]


def db_clear(user=None, company_id=None) -> None:
    with db_lock:
        con = sqlite3.connect(DB_PATH)
        if company_id is not None and user:
            con.execute("DELETE FROM scans WHERE company_id = ? AND user = ?", (company_id, user))
        elif company_id is not None:
            con.execute("DELETE FROM scans WHERE company_id = ?", (company_id,))
        elif user:
            con.execute("DELETE FROM scans WHERE user = ?", (user,))
        else:
            con.execute("DELETE FROM scans")
        con.commit()
        con.close()


def db_delete_ids(ids: list, company_id: int) -> None:
    placeholders = ",".join("?" * len(ids))
    with db_lock:
        con = sqlite3.connect(DB_PATH)
        # company_id guard prevents cross-company deletion
        con.execute(
            f"DELETE FROM scans WHERE id IN ({placeholders}) AND company_id = ?",
            [*ids, company_id]
        )
        con.commit()
        con.close()


