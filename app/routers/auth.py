from typing import Literal

from fastapi import APIRouter, HTTPException
from pwdlib import PasswordHash
from pydantic import BaseModel, EmailStr, Field

from app.database import get_connection

router = APIRouter(prefix="/auth", tags=["auth"])

password_hasher = PasswordHash.recommended()


# Kayıt isteğinde gelmesi gereken bilgileri tanımlar
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=100)
    role: Literal["owner", "customer"] = "customer"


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