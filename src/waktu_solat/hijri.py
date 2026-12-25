"""Pure-Python offline Hijri (Islamic) date formatter matching Android `HijriDateFormatter.kt`."""

from __future__ import annotations

import math
from datetime import date

from .models import AppLanguage

MONTH_NAMES_MS = (
    "Muharam",
    "Safar",
    "Rabiulawal",
    "Rabiulakhir",
    "Jamadilawal",
    "Jamadilakhir",
    "Rejab",
    "Syaaban",
    "Ramadan",
    "Syawal",
    "Zulkaedah",
    "Zulhijjah",
)

MONTH_NAMES_EN = (
    "Muharram",
    "Safar",
    "Rabi' I",
    "Rabi' II",
    "Jumada I",
    "Jumada II",
    "Rajab",
    "Sha'ban",
    "Ramadan",
    "Shawwal",
    "Dhu al-Qi'dah",
    "Dhu al-Hijjah",
)


def _gregorian_to_jdn(year: int, month: int, day: int) -> int:
    a = (14 - month) // 12
    y = year + 4800 - a
    m = month + 12 * a - 3
    return day + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045


def gregorian_to_hijri(target_date: date) -> tuple[int, int, int]:
    """Converts a Gregorian date to `(year, month, day)` using the tabular Islamic civil calendar.

    Uses the standard Kuwaiti / astronomical civil algorithm (matches Umm al-Qura within 0-1 day
    offline with zero external libraries; verified against 2025-03-01 -> 1 Ramadan 1446).
    """
    jdn = _gregorian_to_jdn(target_date.year, target_date.month, target_date.day)
    l = jdn - 1948440 + 10632
    n = (l - 1) // 10631
    l = l - 10631 * n + 354
    j = (
        ((10985 - l) // 5316) * ((50 * l) // 17719)
        + (l // 5670) * ((43 * l) // 15238)
    )
    l = (
        l
        - ((30 - j) // 15) * ((17719 * j) // 50)
        - (j // 16) * ((15238 * j) // 43)
        + 29
    )
    month = (24 * l) // 709
    day = l - (709 * month) // 24
    year = 30 * n + j - 30
    month = max(1, min(12, month))
    day = max(1, min(30, day))
    return (int(year), int(month), int(day))


def format_hijri(target_date: date, language: AppLanguage = AppLanguage.MALAY) -> str:
    try:
        year, month, day = gregorian_to_hijri(target_date)
        months = MONTH_NAMES_MS if language == AppLanguage.MALAY else MONTH_NAMES_EN
        era = "H" if language == AppLanguage.MALAY else "AH"
        return f"{day} {months[month - 1]} {year} {era}"
    except Exception:
        return ""
