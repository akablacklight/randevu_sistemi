from datetime import datetime, timedelta

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.database import get_connection
from app.routers.availability import TR, find_free_slots

router = APIRouter(prefix="/appointments", tags=["appointments"])


# Randevu isteğinde gelmesi gereken bilgileri tanımlar
class AppointmentCreate(BaseModel):
    customer_id: int
    staff_id: int
    service_id: int
    start_at: datetime


# İstenen saat boşsa yeni randevu kaydeder
@router.post("", status_code=201)
def create_appointment(data: AppointmentCreate):
    start_at = data.start_at
    if start_at.tzinfo is None:
        start_at = start_at.replace(tzinfo=TR)
    start_at = start_at.astimezone(TR)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM users WHERE id = %s", (data.customer_id,))
            if cur.fetchone() is None:
                raise HTTPException(status_code=404, detail="Müşteri bulunamadı")

            cur.execute(
                "SELECT 1 FROM staff WHERE id = %s AND is_active = true FOR UPDATE",
                (data.staff_id,),
            )
            if cur.fetchone() is None:
                raise HTTPException(status_code=404, detail="Personel bulunamadı")

            cur.execute(
                "SELECT duration_minutes FROM services WHERE id = %s",
                (data.service_id,),
            )
            service_row = cur.fetchone()
            if service_row is None:
                raise HTTPException(status_code=404, detail="Hizmet bulunamadı")
            duration = service_row[0]

            free_slots = find_free_slots(cur, data.staff_id, duration, start_at.date())
            if start_at not in free_slots:
                raise HTTPException(status_code=409, detail="Bu saat dolu veya uygun değil")

            end_at = start_at + timedelta(minutes=duration)
            cur.execute(
                "INSERT INTO appointments "
                "(customer_id, staff_id, service_id, start_at, end_at, status) "
                "VALUES (%s, %s, %s, %s, %s, 'booked') RETURNING id",
                (data.customer_id, data.staff_id, data.service_id, start_at, end_at),
            )
            new_id = cur.fetchone()[0]

    return {
        "id": new_id,
        "start_at": start_at,
        "end_at": end_at,
        "status": "booked",
    }


    # Randevuyu iptal eder (silmez, durumunu 'cancelled' yapar)
@router.patch("/{appointment_id}/cancel")
def cancel_appointment(appointment_id: int):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT status FROM appointments WHERE id = %s FOR UPDATE",
                (appointment_id,),
            )
            row = cur.fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="Randevu bulunamadı")
            if row[0] != "booked":
                raise HTTPException(status_code=409, detail="Bu randevu iptal edilemez")

            cur.execute(
                "UPDATE appointments SET status = 'cancelled' WHERE id = %s",
                (appointment_id,),
            )

    return {"id": appointment_id, "status": "cancelled"}


