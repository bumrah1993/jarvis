"""
core/auth.py — Authentication System for J.A.R.V.I.S
Handles user registration, login, and secure password storage.
"""

import os
import json
import hashlib
import secrets
from datetime import datetime
from pathlib import Path


DATA_DIR = Path(__file__).parent.parent / "data"
USERS_FILE = DATA_DIR / "users.json"


class AuthManager:
    def __init__(self):
        DATA_DIR.mkdir(exist_ok=True)
        if not USERS_FILE.exists():
            USERS_FILE.write_text(json.dumps({}))

    # ── Internal ─────────────────────────────────────────────

    def _load_users(self) -> dict:
        try:
            return json.loads(USERS_FILE.read_text())
        except Exception:
            return {}

    def _save_users(self, users: dict):
        USERS_FILE.write_text(json.dumps(users, indent=2))

    def _hash_password(self, password: str, salt: str = None) -> tuple[str, str]:
        """Returns (hash, salt) using SHA-256 + random salt."""
        if salt is None:
            salt = secrets.token_hex(16)
        pw_hash = hashlib.sha256((password + salt).encode()).hexdigest()
        return pw_hash, salt

    def _verify_password(self, password: str, stored_hash: str, salt: str) -> bool:
        pw_hash, _ = self._hash_password(password, salt)
        return pw_hash == stored_hash

    # ── Public API ───────────────────────────────────────────

    def register(self, ui) -> bool:
        """Walk user through registration. Returns True on success."""
        ui.divider()
        ui.info("Create your J.A.R.V.I.S account\n")

        # Name
        ui._print("  [cyan]Full Name:[/] ", end="")
        name = input("").strip()
        if not name:
            ui.error("Name cannot be empty.")
            return False

        # Username
        ui._print("  [cyan]Username:[/] ", end="")
        username = input("").strip().lower()
        if not username or len(username) < 3:
            ui.error("Username must be at least 3 characters.")
            return False
        if not username.isalnum():
            ui.error("Username can only contain letters and numbers.")
            return False

        users = self._load_users()
        if username in users:
            ui.error(f"Username '{username}' is already taken.")
            return False

        # Password
        password = ui.get_secret("Password (min 6 chars)")
        if len(password) < 6:
            ui.error("Password must be at least 6 characters.")
            return False

        confirm = ui.get_secret("Confirm Password")
        if password != confirm:
            ui.error("Passwords do not match.")
            return False

        # API Key
        ui._print("  [cyan]Anthropic API Key (sk-ant-...):[/] ", end="")
        import getpass
        api_key = getpass.getpass("").strip()
        if not api_key.startswith("sk-ant"):
            ui.warn("API key doesn't look right — it should start with 'sk-ant'. Saving anyway.")

        # Save
        pw_hash, salt = self._hash_password(password)
        users[username] = {
            "name": name,
            "username": username,
            "password_hash": pw_hash,
            "salt": salt,
            "api_key": api_key,  # stored locally only
            "created_at": datetime.now().isoformat(),
            "last_login": None,
        }
        self._save_users(users)

        ui.success(f"Account created for {name}! You can now log in.")
        return True

    def login(self, ui) -> dict | None:
        """Prompt for credentials, return user dict on success."""
        ui.divider()
        ui.info("Enter your credentials\n")

        ui._print("  [cyan]Username:[/] ", end="")
        username = input("").strip().lower()
        password = ui.get_secret("Password")

        users = self._load_users()

        if username not in users:
            ui.error("Username not found. Please register first.")
            return None

        user = users[username]
        if not self._verify_password(password, user["password_hash"], user["salt"]):
            ui.error("Incorrect password. Access denied.")
            return None

        # Update last login
        users[username]["last_login"] = datetime.now().isoformat()
        self._save_users(users)

        ui.success(f"Welcome back, {user['name']}! Identity verified.")
        return {
            "name": user["name"],
            "username": username,
            "api_key": user["api_key"],
            "created_at": user["created_at"],
        }
