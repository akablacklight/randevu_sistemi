from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.database import get_connection
from app.routers.auth import check_business_owner, get_current_user

router = APIRouter(prefix="/services", tags=["services"])


# Hizmet eklerken gelmesi gereken bilgileri tanımlar
class ServiceCreate(BaseModel):
    business_id: int
    name: str = Field(min_length=1, max_length=100)
    duration_minutes: int = Field(gt=0)
    price: Decimal = Field(ge=0)


# Dışarı dönen hizmet verisinin şeklini tanımlar
class ServiceOut(BaseModel):
    id: int
    business_id: int
    name: str
    duration_minutes: int
    price: Decimal


# İşletmeye yeni hizmet ekler (sadece işletme sahibi)
@router.post("", status_code=201, response_model=ServiceOut)
def create_service(service: ServiceCreate, current_user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        with conn.cursor() as cur:
            check_business_owner(cur, service.business_id, current_user["id"])

            cur.execute(
                """
                INSERT INTO services (business_id, name, duration_minutes, price)
                VALUES (%s, %s, %s, %s)
                RETURNING id, business_id, name, duration_minutes, price
                """,
                (service.business_id, service.name,
                 service.duration_minutes, service.price),
            )
            row = cur.fetchone()
    return {
        "id": row[0], "business_id": row[1], "name": row[2],
        "duration_minutes": row[3], "price": row[4],
    }


# Hizmetleri listeler (herkese açık)
@router.get("", response_model=list[ServiceOut])
def list_services(business_id: int | None = None):
    with get_connection() as conn:
        with conn.cursor() as cur:
            if business_id is None:
                cur.execute(
                    "SELECT id, business_id, name, duration_minutes, price "
                    "FROM services ORDER BY id"
                )
            else:
                cur.execute(
                    "SELECT id, business_id, name, duration_minutes, price "
                    "FROM services WHERE business_id = %s ORDER BY id",
                    (business_id,),
                )
            rows = cur.fetchall()

    return [
        {"id": r[0], "business_id": r[1], "name": r[2],
         "duration_minutes": r[3], "price": r[4]}
        for r in rows
    ]