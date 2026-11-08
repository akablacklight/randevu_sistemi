from datetime import datetime

from app.slots import calculate_slots


def t(hour, minute=0):
    return datetime(2026, 11, 9, hour, minute)


def test_kagit_ornegi():
    result = calculate_slots(
        work_start=t(9),
        work_end=t(11),
        duration_minutes=30,
        booked=[(t(9, 30), t(10))],
    )
    assert result == [t(9), t(10), t(10, 30)]


def test_randevu_yoksa_hepsi_bos():
    result = calculate_slots(t(9), t(10), 30, [])
    assert result == [t(9), t(9, 30)]


def test_uzun_hizmet_mesaiyi_asamaz():
    result = calculate_slots(t(9), t(10), 45, [])
    assert result == [t(9)]