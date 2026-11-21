from datetime import time

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.database import get_connection
from app.routers.auth import check_business_owner, get_current_user


router = APIRouter(prefix="/staff", tags=["staff"])


class StaffCreate(BaseModel):
    business_id: int = Field(gt=0)
    full_name: str = Field(min_length=1, max_length=100)


class WorkingHourItem(BaseModel):
    day_of_week: int = Field(ge=0, le=6)
    start_time: time
    end_time: time


class WorkingHoursUpdate(BaseModel):
    hours: list[WorkingHourItem]


# İşletmeye yeni personel ekler, sadece işletme sahibi yapabilir
@router.post("", status_code=201)
def create_staff(staff: StaffCreate, current_user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        with conn.cursor() as cur:
            check_business_owner(cur, staff.business_id, current_user["id"])

            cur.execute(
                "INSERT INTO staff (business_id, full_name) "
                "VALUES (%s, %s) "
                "RETURNING id, business_id, full_name, is_active",
                (staff.business_id, staff.full_name)
            )
            row = cur.fetchone()

    return {"id": row[0], "business_id": row[1], "full_name": row[2], "is_active": row[3]}


# Bir işletmenin aktif personelini listeler, herkese açık
@router.get("")
def list_staff(business_id: int):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, business_id, full_name, is_active "
                "FROM staff "
                "WHERE business_id = %s AND is_active = TRUE "
                "ORDER BY full_name",
                (business_id,)
            )
            rows = cur.fetchall()

    return [
        {"id": r[0], "business_id": r[1], "full_name": r[2], "is_active": r[3]}
        for r in rows
    ]


# Personelin haftalık çalışma saatlerini kaydeder, sadece işletme sahibi yapabilir
@router.put("/{staff_id}/working-hours")
def set_working_hours(
    staff_id: int, 
    data: WorkingHoursUpdate,
    current_user: dict = Depends(get_current_user),
    ):

    for h in data.hours:
        if h.end_time <= h.start_time:
            raise HTTPException(
                status_code=400,
                detail="Bitiş saati başlangıçtan sonra olmalı",
            )

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT business_id FROM staff WHERE id = %s", (staff_id,))
            staff_row = cur.fetchone()
            if staff_row is None:
                raise HTTPException(status_code=404, detail="Çalışan bulunamadı")

            check_business_owner(cur, staff_row[0], current_user["id"])

            for h in data.hours:
                cur.execute(
                    "INSERT INTO working_hours "
                    "(staff_id, day_of_week, start_time, end_time) "
                    "VALUES (%s, %s, %s, %s) "
                    "ON CONFLICT (staff_id, day_of_week) "
                    "DO UPDATE SET start_time = EXCLUDED.start_time, "
                    "end_time = EXCLUDED.end_time",
                    (staff_id, h.day_of_week, h.start_time, h.end_time),
                )

    return {"staff_id": staff_id, "saved_days": len(data.hours)}


# Personelin çalışma saatlerini gösterir, herkese açık
@router.get("/{staff_id}/working-hours")
def get_working_hours(staff_id: int):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM staff WHERE id = %s", (staff_id,))
            if cur.fetchone() is None:
                raise HTTPException(status_code=404, detail="Çalışan bulunamadı")

            cur.execute(
                "SELECT day_of_week, start_time, end_time "
                "FROM working_hours "
                "WHERE staff_id = %s "
                "ORDER BY day_of_week",
                (staff_id,),
            )
            rows = cur.fetchall()

    return [
        {
            "day_of_week": r[0],
            "start_time": r[1].strftime("%H:%M"),
            "end_time": r[2].strftime("%H:%M"),
        }
        for r in rows
    ]