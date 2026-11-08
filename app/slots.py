from datetime import datetime, timedelta

def calculate_slots(
        work_start: datetime,
        work_end: datetime,
        duration_minutes: int,
        booked: list[tuple[datetime, datetime]],
        step_minutes: int = 30,
) -> list[datetime]:

    duration = timedelta(minutes=duration_minutes)
    step = timedelta(minutes=step_minutes)

    slots = []
    current = work_start

    while current + duration <= work_end:
        slot_end = current + duration

        is_free = True
        for b_start, b_end in booked:
            if current < b_end and slot_end > b_start:
                is_free = False
                break

        if is_free:
            slots.append(current)

        current += step

    return slots