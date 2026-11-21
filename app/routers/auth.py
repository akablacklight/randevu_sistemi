import os
from datetime import datetime, timedelta, timezone

from typing import Literal

import jwt
from dotenv import load_dotenv

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from pydantic import BaseModel, EmailStr, Field

from app.database import get_connection


load_dotenv()

router = APIRouter(prefix="/auth", tags=["auth"])

password_hasher = PasswordHash.recommended()

SECRET_KEY = os.environ["SECRET_KEY"]
ALGORITHM = "HS256"
TOKEN_MINUTES = 60
bearer_scheme = HTTPBearer()

# Kayıt isteğinde gelmesi gereken bilgileri tanımlar
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=100)
    role: Literal["owner", "customer"] = "customer"


# Giriş isteğinde gelmesi gereken bilgileri tanımlar
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# Yeni kullanıcı kaydeder, şifreyi hash'leyerek saklar
@router.post("/register", status_code=201)
def register(data: RegisterRequest):
    email = data.email.lower()

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM users WHERE email = %s", (email,))
            if cur.fetchone() is not None:
                raise HTTPException(status_code=409, detail="Bu e-posta zaten kayıtlı")

            password_hash = password_hasher.hash(data.password)

            cur.execute(
                "INSERT INTO users (email, password_hash, full_name, role) "
                "VALUES (%s, %s, %s, %s) RETURNING id",
                (email, password_hash, data.full_name, data.role),
            )
            new_id = cur.fetchone()[0]

    return {
        "id": new_id,
        "email": email,
        "full_name": data.full_name,
        "role": data.role,
    }



# E-posta ve şifreyi kontrol eder, doğruysa token verir
@router.post("/login")
def login(data: LoginRequest):
    email = data.email.lower()

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, password_hash, role FROM users WHERE email = %s",
                (email,),
            )
            row = cur.fetchone()

    if row is None or not password_hasher.verify(data.password, row[1]):
        raise HTTPException(status_code=401, detail="E-posta veya şifre hatalı")

    expires_at = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_MINUTES)
    payload = {"sub": str(row[0]), "role": row[2], "exp": expires_at}
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

    return {"access_token": token, "token_type": "bearer"}


# Token'ı doğrular, geçerliyse kullanıcının id ve rolünü döndürür
def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Geçersiz veya süresi dolmuş token")

    return {"id": int(payload["sub"]), "role": payload["role"]}


# Token sahibinin kim olduğunu gösterir (deneme amaçlı)
@router.get("/me")
def me(current_user: dict = Depends(get_current_user)):
    return current_user


# Kullanıcının bu işletmenin sahibi olduğunu kontrol eder, değilse hata verir
def check_business_owner(cur, business_id: int, user_id: int):
    cur.execute("SELECT owner_id FROM businesses WHERE id = %s", (business_id,))
    row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="İşletme bulunamadı")
    if row[0] != user_id:
        raise HTTPException(status_code=403, detail="Bu işletme üzerinde yetkiniz yok")