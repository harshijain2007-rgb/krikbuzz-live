
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from passlib.context import CryptContext
from jose import jwt, JWTError


# SETTINGS

DB_PATH = Path(__file__).resolve().parent.parent / "krikbuzz.db"

SECRET_KEY = "krikbuzz-development-secret-change-before-deployment"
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
        db.commit()


# REQUEST MODELS

class RegisterRequest(BaseModel):
    username: str
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


# PASSWORD FUNCTIONS

def hash_password(password):
    return password_context.hash(password)


def verify_password(password, hashed_password):
    return password_context.verify(password, hashed_password)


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

    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


# REGISTER

@router.post("/register")
def register(data: RegisterRequest):

    if len(data.username.strip()) < 3:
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
                (data.username.strip(), hashed)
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


# LOGIN

@router.post("/login")
def login(data: LoginRequest):

    with sqlite3.connect(DB_PATH) as db:
        db.row_factory = sqlite3.Row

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
            detail="Incorrect username or password"
        )

    token = create_access_token(
        user["id"],
        user["username"],
        user["role"]
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "username": user["username"],
        "role": user["role"]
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
            "SELECT id, username, role FROM users WHERE id = ?",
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
