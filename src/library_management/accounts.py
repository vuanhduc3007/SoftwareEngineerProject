"""Local email accounts. A reader owns exactly one member record."""

import hashlib
import hmac
import re
import secrets
from dataclasses import dataclass

from .database import connection_scope, initialize_database


@dataclass(frozen=True)
class Account:
    email: str
    name: str
    role: str
    member_id: int | None


def _digest(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)


class Accounts:
    def __init__(self, path):
        initialize_database(path)
        self.path = path
        self.current = None

    def has_admin(self):
        with connection_scope(self.path) as db:
            return bool(db.execute("SELECT 1 FROM accounts WHERE role='admin'").fetchone())

    def register(self, name, email, password, *, admin=False):
        email = email.strip().casefold()
        name = name.strip()
        if not name or len(name) > 100:
            raise ValueError("Enter a name of up to 100 characters.")
        if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+", email):
            raise ValueError("Enter a valid email address.")
        if len(password) < 8 or not password.strip():
            raise ValueError("Use at least 8 characters for your password.")
        salt = secrets.token_bytes(16)
        digest = _digest(password, salt)
        with connection_scope(self.path) as db:
            db.execute("BEGIN IMMEDIATE")
            initialized = db.execute("SELECT 1 FROM accounts WHERE role='admin'").fetchone()
            if admin and initialized and not (self.current and self.current.role == "admin"):
                raise PermissionError("Sign in as an administrator first.")
            if not admin and not initialized:
                raise ValueError("Set up the first administrator first.")
            if db.execute("SELECT 1 FROM accounts WHERE email=?", (email,)).fetchone():
                raise ValueError("This email is already registered.")
            member_id = None
            if not admin:
                member_id = db.execute(
                    "INSERT INTO members(name, email, phone) VALUES (?, ?, '')", (name, email)
                ).lastrowid
            db.execute(
                "INSERT INTO accounts(name,email,salt,digest,role,member_id) VALUES (?,?,?,?,?,?)",
                (name, email, salt, digest, "admin" if admin else "reader", member_id),
            )

    def login(self, email, password):
        self.logout()
        with connection_scope(self.path) as db:
            row = db.execute(
                "SELECT * FROM accounts WHERE email=?", (email.strip().casefold(),)
            ).fetchone()
        digest = _digest(password, row["salt"] if row else bytes(16))
        if not row or not hmac.compare_digest(row["digest"], digest):
            raise ValueError("Incorrect email or password.")
        self.current = Account(row["email"], row["name"], row["role"], row["member_id"])

    def logout(self):
        self.current = None

    def require(self, role):
        if not self.current or self.current.role != role:
            raise PermissionError("Access denied.")
        return self.current
