from datetime import date, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.database import get_connection
from app.routers.auth import get_current_user, check_business_owner
from app.routers.availability import TR, find_free_slots

router = APIRouter(prefix="/appointments", tags=["appointments"])


# Randevu isteğinde gelmesi gereken bilgileri tanımlar
class AppointmentCreate(BaseModel):
    # customer_id: int
    staff_id: int
    service_id: int
    start_at: datetime


# İstenen saat boşsa yeni randevu kaydeder
@router.post("", status_code=201)
def create_appointment(data: AppointmentCreate, current_user: dict = Depends(get_current_user)):
    customer_id = current_user["id"]
    start_at = data.start_at
    if start_at.tzinfo is None:
        start_at = start_at.replace(tzinfo=TR)
    start_at = start_at.astimezone(TR)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM users WHERE id = %s", (customer_id,))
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
                (customer_id, data.staff_id, data.service_id, start_at, end_at),
            )
            new_id = cur.fetchone()[0]

    return {
        "id": new_id,
        "customer_id": customer_id,
        "start_at": start_at,
        "end_at": end_at,
        "status": "booked",
    }


# Randevuyu iptal eder (silmez, durumunu 'cancelled' yapar)
@router.patch("/{appointment_id}/cancel")
def cancel_appointment(appointment_id: int, current_user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT a.status, a.customer_id, b.owner_id "
                "FROM appointments a "
                "JOIN staff s ON s.id = a.staff_id "
                "JOIN businesses b ON b.id = s.business_id "
                "WHERE a.id = %s "
                "FOR UPDATE OF a",
                (appointment_id,),
            )
            
            row = cur.fetchone()

            if row is None:
                raise HTTPException(status_code=404, detail="Randevu bulunamadı")
            
            is_customer = row[1] == current_user["id"]
            is_owner = row[2] == current_user["id"]
            if not (is_customer or is_owner):
                raise HTTPException(status_code=403, detail="Bu randevu üzerinde yetkiniz yok")  
            
            if row[0] != "booked":
                raise HTTPException(status_code=409, detail="Bu randevu iptal edilemez")

            cur.execute(
                "UPDATE appointments SET status = 'cancelled' WHERE id = %s",
                (appointment_id,),
            )

    return {"id": appointment_id, "status": "cancelled"}


# Personelin verilen gündeki randevularını saat sırasıyla listeler
@router.get("")
def list_appointments(staff_id: int, day: date = Query(alias="date"), current_user: dict = Depends(get_current_user)):
    day_start = datetime.combine(day, datetime.min.time(), tzinfo=TR)
    day_end = day_start + timedelta(days=1)

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("SELECT business_id FROM staff WHERE id = %s", (staff_id,))
            staff_row = cur.fetchone()
            if staff_row is None:
                raise HTTPException(status_code=404, detail="Personel bulunamadı")

            check_business_owner(cur, staff_row[0], current_user["id"])

            cur.execute(
                "SELECT a.id, a.start_at, a.end_at, a.status, a.customer_id, "
                "u.full_name, s.name "
                "FROM appointments a "
                "JOIN users u ON u.id = a.customer_id "
                "JOIN services s ON s.id = a.service_id "
                "WHERE a.staff_id = %s AND a.start_at >= %s AND a.start_at < %s "
                "ORDER BY a.start_at",
                (staff_id, day_start, day_end),
            )
            rows = cur.fetchall()

    return [
        {
            "id": row[0],
            "start_at": row[1],
            "end_at": row[2],
            "status": row[3],
            "customer_id": row[4],
            "customer_name": row[5],
            "service_name": row[6],
        }
        for row in rows
    ]


# Giriş yapmış kullanıcının kendi randevularını listeler
@router.get("/me")
def list_my_appointments(current_user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT a.id, b.name, s.full_name, sv.name, a.start_at, a.end_at, a.status "
                "FROM appointments a "
                "JOIN staff s ON s.id = a.staff_id "
                "JOIN businesses b ON b.id = s.business_id "
                "JOIN services sv ON sv.id = a.service_id "
                "WHERE a.customer_id = %s "
                "ORDER BY a.start_at",
                (current_user["id"],),
            )
            rows = cur.fetchall()
    return [
        {
            "id": r[0],
            "business_name": r[1],
            "staff_name": r[2],
            "service_name": r[3],
            "start_at": r[4],
            "end_at": r[5],
            "status": r[6],
        }
        for r in rows
    ]



# Randevu durumunu değiştirirken gelmesi gereken bilgiyi tanımlar
class StatusUpdate(BaseModel):
    status: Literal["completed", "no_show"]


# Randevuyu tamamlandı veya gelmedi olarak işaretler, sadece işletme sahibi yapabilir
@router.patch("/{appointment_id}/status")
def update_appointment_status(
    appointment_id: int,
    data: StatusUpdate,
    current_user: dict = Depends(get_current_user),
):
    
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT a.status, a.start_at, b.owner_id "
                "FROM appointments a "
                "JOIN staff s ON s.id = a.staff_id "
                "JOIN businesses b ON b.id = s.business_id "
                "WHERE a.id = %s "
                "FOR UPDATE OF a",
                (appointment_id,),
            )
            row = cur.fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="Randevu bulunamadı")
            status, start_at, owner_id = row
            if owner_id != current_user["id"]:
                raise HTTPException(status_code=403, detail="Bu randevu üzerinde yetkiniz yok")
            if status != "booked":
                raise HTTPException(status_code=409, detail="Sadece aktif randevunun durumu değiştirilebilir")
            if start_at > datetime.now(TR):
                raise HTTPException(status_code=400, detail="Randevu saati henüz gelmedi")
            cur.execute(
                "UPDATE appointments SET status = %s WHERE id = %s",
                (data.status, appointment_id),
            )
    return {"id": appointment_id, "status": data.status}

