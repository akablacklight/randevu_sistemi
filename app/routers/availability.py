from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException

from app.database import get_connection
from app.slots import calculate_slots

router = APIRouter(prefix="/availability", tags=["availability"])

TR = timezone(timedelta(hours=3))


@router.get("")
def get_availability(staff_id: int, service_id: int, date: date):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT duration_minutes FROM services WHERE id = %s",
                (service_id,),
            )
            service_row = cur.fetchone()
            if service_row is None:
                raise HTTPException(status_code=404, detail="Hizmet bulunamadı")

            cur.execute(
                "SELECT start_time, end_time FROM working_hours "
                "WHERE staff_id = %s AND day_of_week = %s",
                (staff_id, date.weekday()),
            )
            hours_row = cur.fetchone()
            if hours_row is None:
                return []

            day_start = datetime.combine(date, datetime.min.time(), tzinfo=TR)
            day_end = day_start + timedelta(days=1)

            cur.execute(
                "SELECT start_at, end_at FROM appointments "
                "WHERE staff_id = %s AND status = 'booked' "
                "AND start_at >= %s AND start_at < %s",
                (staff_id, day_start, day_end),
            )
            booked = cur.fetchall()

    work_start = datetime.combine(date, hours_row[0], tzinfo=TR)
    work_end = datetime.combine(date, hours_row[1], tzinfo=TR)

    slots = calculate_slots(work_start, work_end, service_row[0], booked)

    return [s.strftime("%H:%M") for s in slots]