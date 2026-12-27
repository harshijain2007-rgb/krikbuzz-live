
import sqlite3
import getpass
from pathlib import Path

from app.auth import hash_password

DB_PATH = Path(__file__).resolve().parent / "krikbuzz.db"


def create_admin():
    username = input("Enter admin username: ").strip()
    password = getpass.getpass("Enter admin password: ")

    if len(username) < 3:
        print("Username must have at least 3 characters.")
        return

    if len(password) < 8:
        print("Password must have at least 8 characters.")
        return

    hashed = hash_password(password)

    with sqlite3.connect(DB_PATH) as db:
        existing = db.execute(
            "SELECT id FROM users WHERE username = ?",
            (username,)
        ).fetchone()

        if existing:
            db.execute(
                "UPDATE users SET role = 'admin', password_hash = ? WHERE username = ?",
                (hashed, username)
            )
            print("Existing account upgraded to admin.")
        else:
            db.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, 'admin')",
                (username, hashed)
            )
            print("Admin account created successfully!")

        db.commit()


if __name__ == "__main__":
    create_admin()
