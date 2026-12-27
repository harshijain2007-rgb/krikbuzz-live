

import sqlite3
import os
import re

from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from passlib.context import CryptContext
from jose import jwt, JWTError


# SETTINGS

DB_PATH = Path(__file__).resolve().parent.parent / "krikbuzz.db"

SECRET_KEY = os.getenv(
    "JWT_SECRET_KEY",
    "krikbuzz-development-secret-change-before-deployment"
)

ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 60

password_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)

security = HTTPBearer()

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


# DATABASE

def initialize_auth_database():

    with sqlite3.connect(DB_PATH) as db:

        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'fan'
            )
        """)

        columns = {
            row[1]
            for row in db.execute("PRAGMA table_info(users)")
        }

        if "email" not in columns:
            db.execute("ALTER TABLE users ADD COLUMN email TEXT")

        if "name" not in columns:
            db.execute("ALTER TABLE users ADD COLUMN name TEXT")

        db.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email
            ON users(email)
            WHERE email IS NOT NULL
        """)

        db.commit()


# REQUEST MODELS

class RegisterRequest(BaseModel):
    username: str
    password: str


class SignupRequest(BaseModel):
    email: str
    password: str
    name: str


class LoginRequest(BaseModel):
    password: str
    username: Optional[str] = None
    email: Optional[str] = None


# PASSWORD FUNCTIONS

def hash_password(password):
    return password_context.hash(password)


def verify_password(password, hashed_password):
    return password_context.verify(password, hashed_password)

# CREATE DEPLOYED ADMIN FROM ENVIRONMENT VARIABLES

def initialize_admin_from_env():

    username = os.getenv("ADMIN_USERNAME", "").strip()
    password = os.getenv("ADMIN_PASSWORD", "")

    if not username or not password:
        print("Admin setup skipped: environment variables missing.")
        return

    if len(username) < 3 or len(password) < 12:
        raise ValueError(
            "Admin username must have 3+ characters "
            "and password must have 12+ characters."
        )

    hashed = hash_password(password)

    with sqlite3.connect(DB_PATH) as db:
        db.execute("""
            INSERT INTO users (username, password_hash, role)
            VALUES (?, ?, 'admin')
            ON CONFLICT(username) DO UPDATE SET
                password_hash = excluded.password_hash,
                role = 'admin'
        """, (username, hashed))

        db.commit()

    print("Configured admin account is ready.")
# TOKEN FUNCTIONS

def create_access_token(user_id, username, role):

    expires = datetime.now(timezone.utc) + timedelta(
        minutes=TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "exp": expires
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


# USERNAME GENERATOR FOR EMAIL SIGNUP

def generate_username(name, email):

    base = re.sub(
        r"[^a-zA-Z0-9_]",
        "",
        name.replace(" ", "_")
    )[:25]

    if not base:
        base = email.split("@")[0][:25]

    username = base
    counter = 1

    with sqlite3.connect(DB_PATH) as db:

        while db.execute(
            "SELECT id FROM users WHERE username = ?",
            (username,)
        ).fetchone():

            counter += 1
            username = f"{base[:25]}_{counter}"

    return username


# OLD REGISTRATION ROUTE
# Preserved for the existing frontend.

@router.post("/register")
def register(data: RegisterRequest):

    username = data.username.strip()

    if len(username) < 3:
        raise HTTPException(
            status_code=400,
            detail="Username must have at least 3 characters"
        )

    if len(data.password) < 8:
        raise HTTPException(
            status_code=400,
            detail="Password must have at least 8 characters"
        )

    hashed = hash_password(data.password)

    try:
        with sqlite3.connect(DB_PATH) as db:

            cursor = db.execute(
                """
                INSERT INTO users (username, password_hash, role)
                VALUES (?, ?, 'fan')
                """,
                (username, hashed)
            )

            user_id = cursor.lastrowid
            db.commit()

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Username already exists"
        )

    return {
        "message": "Registration successful",
        "user_id": user_id,
        "role": "fan"
    }


# COMPETITION SIGNUP ROUTE

@router.post("/signup")
def signup(data: SignupRequest):

    email = data.email.strip().lower()
    name = data.name.strip()

    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        raise HTTPException(
            status_code=400,
            detail="Enter a valid email address"
        )

    if not name:
        raise HTTPException(
            status_code=400,
            detail="Name cannot be empty"
        )

    if len(data.password) < 8:
        raise HTTPException(
            status_code=400,
            detail="Password must have at least 8 characters"
        )

    username = generate_username(name, email)
    hashed = hash_password(data.password)

    try:
        with sqlite3.connect(DB_PATH) as db:

            cursor = db.execute(
                """
                INSERT INTO users
                (username, password_hash, role, email, name)
                VALUES (?, ?, 'fan', ?, ?)
                """,
                (username, hashed, email, name)
            )

            user_id = cursor.lastrowid
            db.commit()

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists"
        )

    return {
        "message": "Signup successful",
        "user": {
            "id": user_id,
            "username": username,
            "email": email,
            "name": name,
            "role": "fan"
        }
    }


# LOGIN
# Accepts either the old username or competition email.

@router.post("/login")
def login(data: LoginRequest):

    if not data.username and not data.email:
        raise HTTPException(
            status_code=400,
            detail="Username or email is required"
        )

    with sqlite3.connect(DB_PATH) as db:

        db.row_factory = sqlite3.Row

        if data.email:

            user = db.execute(
                "SELECT * FROM users WHERE email = ?",
                (data.email.strip().lower(),)
            ).fetchone()

        else:

            user = db.execute(
                "SELECT * FROM users WHERE username = ?",
                (data.username.strip(),)
            ).fetchone()

    if not user or not verify_password(
        data.password,
        user["password_hash"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect username/email or password"
        )

    token = create_access_token(
        user["id"],
        user["username"],
        user["role"]
    )

    user_data = {
        "id": user["id"],
        "username": user["username"],
        "email": user["email"],
        "name": user["name"] or user["username"],
        "role": user["role"]
    }

    return {
        # Existing frontend compatibility
        "access_token": token,
        "token_type": "bearer",
        "username": user["username"],
        "role": user["role"],

        # Competition compatibility
        "token": token,
        "user": user_data
    }


# VERIFY LOGIN TOKEN

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):

    token = credentials.credentials

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        user_id = int(payload["sub"])

    except (JWTError, KeyError, ValueError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired login token"
        )

    with sqlite3.connect(DB_PATH) as db:

        db.row_factory = sqlite3.Row

        user = db.execute(
            """
            SELECT id, username, role, email, name
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    return dict(user)


# ADMIN-ONLY ACCESS

def get_admin_user(user=Depends(get_current_user)):

    if user["role"] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    return user


# CURRENT USER ROUTE

@router.get("/me")
def current_user(user=Depends(get_current_user)):
    return user


# ADMIN TEST ROUTE

@router.get("/admin-check")
def admin_check(user=Depends(get_admin_user)):

    return {
        "message": "Welcome, admin!",
        "username": user["username"]
    }


# AUTOMATIC DATABASE MIGRATION

initialize_auth_database()
