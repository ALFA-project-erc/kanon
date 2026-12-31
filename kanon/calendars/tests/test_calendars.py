import math

import hypothesis.strategies as st
import pytest
from hypothesis import given

from kanon.calendars import Calendar, Date
from kanon.calendars.calendars import (
    Era,
    Julian,
    float_to_hm,
    hm_to_float,
    hours_to_day,
)
from kanon.units import Sexagesimal


def test_init():
    era = Era("test", 10)

    assert era.days_from_epoch(20) == 10

    new_cal = Julian(era)
    assert new_cal.era == era
    assert new_cal.name in Calendar.registry

    assert new_cal.__repr__() == "Calendar(Julian test)"

    with pytest.raises(ValueError):
        Julian(era)

    with pytest.raises(ValueError):
        new_cal.jdn_at_ymd(1, 50, 1)
    with pytest.raises(ValueError):
        new_cal.jdn_at_ymd(1, 1, 50)
    with pytest.raises(ValueError):
        new_cal.jdn_at_ymd(0, 1, 10)


def test_first_day():
    for cal in Calendar.registry.values():
        assert cal.jdn_at_ymd(1, 1, 1) == cal.era.epoch
        assert Date(cal, (1, 1, 1)).days_from_epoch() == 0


@pytest.mark.parametrize(
    "jdn, ymd",
    [
        (-1, (-1, 12, 31)),
        (0, (1, 1, 1)),
        (59, (1, 2, 29)),
        (60, (1, 3, 1)),
        (1155, (4, 3, 1)),
        (1520, (5, 2, 29)),
    ],
)
def test_julian_era_leap_years(jdn, ymd):
    cal = Calendar.registry["Julian Julian Era"]
    assert cal.from_julian_days(jdn).ymd == ymd
    assert cal.jdn_at_ymd(*ymd) == jdn


def test_from_julian():
    cal = Calendar.registry["Julian A.D."]
    days = cal.jdn_at_ymd(2, 1, 1)

    assert cal.from_julian_days(days).jdn == days
    assert cal.from_julian_days(640234).jdn == 640234
    assert cal.from_julian_days(cal.era.epoch - 1).jdn == cal.era.epoch - 1


@given(st.integers(1, 10000), st.integers(1, 12), st.integers(1, 28))
def test_dates_hypothesis(y: int, m: int, d: int):
    cal = Calendar.registry["Julian A.D."]

    date = Date(cal, (y, m, d))

    assert cal.from_julian_days(date.jdn) == date
    assert cal.get_time(y, m, d) == date.to_time()


def test_conversion():
    arabic = Calendar.registry["Arabic Civil Hijra"]
    julian = Calendar.registry["Julian A.D."]

    date = Date(arabic, (1, 1, 1))
    conversion = date.to_calendar(julian)
    assert conversion.ymd == (622, 7, 16)


def test_date():
    cal = Calendar.registry["Julian A.D."]
    date = Date(cal, (-4713, 1, 1))

    assert date.to_time().to_value("jd") == 0
    assert str(date) == "1 Ianuarius -4713 A.D. in Julian 12:00"

    date = Date(cal, (-1, 1, 1))

    assert date.to_time().to_value("jd") == 1721058
    assert str(date) == "1 Ianuarius -1 A.D. in Julian 12:00"

    date = Date(cal, (20, 3, 12))
    assert (date + 1).jdn == date.jdn + 1
    assert (date - 1).jdn == date.jdn - 1

    assert "13:30" in str(Date(cal, (1, 1, 1), Sexagesimal("13; 30")))

    with pytest.raises(ValueError) as err:
        Date(cal, (1, 1, 1), -1)

    assert "Time must be" in str(err)

    assert Date(cal, (2021, 7, 1), 0.2) + 0 == Date(cal, (2021, 7, 1), 0.2)


def test_jdn_at_ymd():
    cal = Calendar.registry["Julian A.D."]

    assert cal.jdn_at_ymd(-1, 12, 31) + 1 == cal.jdn_at_ymd(1, 1, 1)
    assert cal.jdn_at_ymd(-2, 12, 31) + 1 == cal.jdn_at_ymd(-1, 1, 1)

    assert cal.jdn_at_ymd(61, 1, 1) == 1743339

    assert cal.jdn_at_ymd(60, 12, 31) != cal.jdn_at_ymd(61, 1, 1)


def test_persian():
    cal_normal = Calendar.registry["Persian Yazdigird Andarjah at the end"]
    cal_variant = Calendar.registry["Persian Yazdigird Andarjah after Ābān"]

    assert len(cal_normal.months) == len(cal_variant.months)
    assert cal_normal.months[-1].name == cal_variant.months[8].name


def test_dates_fraction():
    cal = Calendar.registry["Julian A.D."]

    assert cal.from_julian_days(5000.6) != cal.from_julian_days(5000)

    date = Date(cal, (5, 2, 3), Sexagesimal(24) * 0.4)

    assert math.isclose(hours_to_day((date + 1).hours), 0.4)

    assert (date + 1).ymd == (5, 2, 4)


def test_time_convert():
    assert float_to_hm(hm_to_float(12, 30)) == (12, 30)

    with pytest.raises(ValueError) as err:
        hm_to_float(-1, 5)

    assert "Incorrect" in str(err)

    with pytest.raises(ValueError) as err:
        float_to_hm(2)

    assert "Incorrect" in str(err)
