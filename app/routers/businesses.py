from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.database import get_connection
from app.routers.auth import get_current_user


router = APIRouter(prefix="/businesses", tags=["businesses"])


# İşletme açarken gelmesi gereken bilgileri tanımlar
class BusinessCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


# Yeni işletme açar, açan kişiyi sahip yapar
@router.post("", status_code=201)
def create_business(data: BusinessCreate, current_user: dict = Depends(get_current_user)):
    owner_id = current_user["id"]
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO businesses (owner_id, name) "
                "VALUES (%s, %s) RETURNING id, owner_id, name, created_at",
                (owner_id, data.name),
            )
            row = cur.fetchone()
            cur.execute("UPDATE users SET role = 'owner' WHERE id = %s", (owner_id,))
    return {"id": row[0], "owner_id": row[1], "name": row[2], "created_at": row[3]}


# Tüm işletmeleri listeler (herkese açık)
@router.get("")
def list_businesses():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, owner_id, name, created_at FROM businesses ORDER BY id")
            rows = cur.fetchall()
    return [{"id": r[0], "owner_id": r[1], "name": r[2], "created_at": r[3]} for r in rows]


# Tek bir işletmenin bilgisini döndürür (herkese açık)
@router.get("/{business_id}")
def get_business(business_id: int):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, owner_id, name, created_at FROM businesses WHERE id = %s",
                (business_id,),
            )
            row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="İşletme bulunamadı")
    return {"id": row[0], "owner_id": row[1], "name": row[2], "created_at": row[3]}


# İşletmede randevusuna gelmeyen müşterileri sayısıyla listeler
@router.get("/{business_id}/no-shows")
def list_no_shows(business_id: int, current_user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT owner_id FROM businesses WHERE id = %s", (business_id,))
            business = cur.fetchone()
            if business is None:
                raise HTTPException(status_code=404, detail="İşletme bulunamadı")
            if business[0] != current_user["id"]:
                raise HTTPException(status_code=403, detail="Bu işletmenin sahibi değilsiniz")
            cur.execute(
                "SELECT u.id, u.full_name, u.email, COUNT(*) AS no_show_count "
                "FROM appointments a "
                "JOIN staff s ON s.id = a.staff_id "
                "JOIN users u ON u.id = a.customer_id "
                "WHERE s.business_id = %s AND a.status = 'no_show' "
                "GROUP BY u.id, u.full_name, u.email "
                "ORDER BY no_show_count DESC",
                (business_id,),
            )
            rows = cur.fetchall()
    return [
        {"customer_id": r[0], "full_name": r[1], "email": r[2], "no_show_count": r[3]}
        for r in rows
    ]