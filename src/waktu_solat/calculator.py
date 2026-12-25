"""Offline astronomical prayer-time calculator, next-prayer resolver, and travel distance math.

Direct line-for-line Python port of Android `PrayerTimeCalculator.kt`, `NextPrayerResolver.kt`,
and `DeviceLocationProvider.kt` distance checks.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo

from .models import (
    AppLanguage,
    AsrMethod,
    CalculationMethod,
    DailyPrayerTimes,
    HighLatitudeRule,
    PrayerType,
    UserLocation,
)

_SUNRISE_SUNSET_ANGLE = 0.833
_REFINEMENT_ITERATIONS = 2
_EARTH_RADIUS_METERS = 6_371_008.8


@dataclass(frozen=True)
class _SunPosition:
    declination: float
    equation_of_time: float


@dataclass(frozen=True)
class _SolarTimes:
    fajr: float
    sunrise: float
    dhuhr: float
    asr: float
    sunset: float
    maghrib: float
    isha: float


@dataclass(frozen=True)
class PrayerScheduleState:
    today_times: DailyPrayerTimes
    current_prayer: Optional[PrayerType]
    next_prayer: PrayerType
    next_prayer_time: datetime
    is_next_prayer_tomorrow: bool
    time_remaining: timedelta


def _deg_to_rad(deg: float) -> float:
    return deg * math.pi / 180.0


def _rad_to_deg(rad: float) -> float:
    return rad * 180.0 / math.pi


def _sin_deg(deg: float) -> float:
    return math.sin(_deg_to_rad(deg))


def _cos_deg(deg: float) -> float:
    return math.cos(_deg_to_rad(deg))


def _tan_deg(deg: float) -> float:
    return math.tan(_deg_to_rad(deg))


def _asin_deg(x: float) -> float:
    return _rad_to_deg(math.asin(x))


def _acos_deg(x: float) -> float:
    return _rad_to_deg(math.acos(x))


def _atan2_deg(y: float, x: float) -> float:
    return _rad_to_deg(math.atan2(y, x))


def _acot_deg(x: float) -> float:
    return _rad_to_deg(math.atan(1.0 / x))


def _fix(value: float, modulus: float) -> float:
    result = value - modulus * math.floor(value / modulus)
    return result + modulus if result < 0.0 else result


def _fix_angle(a: float) -> float:
    return _fix(a, 360.0)


def _fix_hour(h: float) -> float:
    return _fix(h, 24.0)


def _time_diff(time1: float, time2: float) -> float:
    return _fix_hour(time2 - time1)


def _julian_date(year: int, month: int, day: int) -> float:
    if month <= 2:
        year -= 1
        month += 12
    a = math.floor(year / 100.0)
    b = 2.0 - a + math.floor(a / 4.0)
    return math.floor(365.25 * (year + 4716)) + math.floor(30.6001 * (month + 1)) + day + b - 1524.5


def _sun_position(jd: float) -> _SunPosition:
    d = jd - 2451545.0
    g = _fix_angle(357.529 + 0.98560028 * d)
    q = _fix_angle(280.459 + 0.98564736 * d)
    l = _fix_angle(q + 1.915 * _sin_deg(g) + 0.020 * _sin_deg(2.0 * g))
    e = 23.439 - 0.00000036 * d

    ra = _atan2_deg(_cos_deg(e) * _sin_deg(l), _cos_deg(l)) / 15.0
    eqt = q / 15.0 - _fix_hour(ra)
    decl = _asin_deg(_sin_deg(e) * _sin_deg(l))
    return _SunPosition(declination=decl, equation_of_time=eqt)


def _mid_day(j_date: float, time_fraction: float) -> float:
    eqt = _sun_position(j_date + time_fraction).equation_of_time
    return _fix_hour(12.0 - eqt)


def _sun_angle_time(
    j_date: float,
    latitude: float,
    angle: float,
    time_fraction: float,
    ccw: bool,
) -> float:
    decl = _sun_position(j_date + time_fraction).declination
    noon = _mid_day(j_date, time_fraction)
    numerator = -_sin_deg(angle) - _sin_deg(decl) * _sin_deg(latitude)
    denominator = _cos_deg(decl) * _cos_deg(latitude)
    if abs(denominator) < 1e-12:
        return math.nan
    cos_h = numerator / denominator
    if cos_h < -1.0 or cos_h > 1.0:
        return math.nan
    hour_angle = _acos_deg(cos_h) / 15.0
    return noon + (-hour_angle if ccw else hour_angle)


def _asr_time(j_date: float, latitude: float, shadow_factor: float, time_fraction: float) -> float:
    decl = _sun_position(j_date + time_fraction).declination
    altitude = _acot_deg(shadow_factor + _tan_deg(abs(latitude - decl)))
    return _sun_angle_time(j_date, latitude, -altitude, time_fraction, ccw=False)


def _day_portion(hours: float, fallback_hours: float) -> float:
    return (fallback_hours if math.isnan(hours) else hours) / 24.0


def _night_portion(angle: float, rule: HighLatitudeRule) -> float:
    if rule == HighLatitudeRule.SEVENTH_OF_THE_NIGHT:
        return 1.0 / 7.0
    if rule == HighLatitudeRule.TWILIGHT_ANGLE:
        return angle / 60.0
    return 0.5


def _adjust_high_latitudes(
    times: _SolarTimes,
    method: CalculationMethod,
    rule: HighLatitudeRule,
) -> _SolarTimes:
    safe_sunrise = times.dhuhr - 6.0 if math.isnan(times.sunrise) else times.sunrise
    safe_sunset = times.dhuhr + 6.0 if math.isnan(times.sunset) else times.sunset
    safe_maghrib = safe_sunset if math.isnan(times.maghrib) else times.maghrib

    night_duration = _time_diff(safe_sunset, safe_sunrise)

    effective_rule = rule
    if rule == HighLatitudeRule.NONE and (math.isnan(times.fajr) or math.isnan(times.isha)):
        effective_rule = HighLatitudeRule.MIDDLE_OF_THE_NIGHT

    if effective_rule == HighLatitudeRule.NONE:
        adjusted_fajr = times.fajr
    else:
        fajr_portion = _night_portion(method.fajr_angle, effective_rule) * night_duration
        if math.isnan(times.fajr) or _time_diff(times.fajr, safe_sunrise) > fajr_portion:
            adjusted_fajr = safe_sunrise - fajr_portion
        else:
            adjusted_fajr = times.fajr

    if method.isha_interval_minutes is not None:
        adjusted_isha = safe_maghrib + method.isha_interval_minutes / 60.0
    elif effective_rule == HighLatitudeRule.NONE:
        adjusted_isha = times.isha
    else:
        isha_angle = method.isha_angle if method.isha_angle is not None else 17.0
        isha_portion = _night_portion(isha_angle, effective_rule) * night_duration
        if math.isnan(times.isha) or _time_diff(safe_sunset, times.isha) > isha_portion:
            adjusted_isha = safe_sunset + isha_portion
        else:
            adjusted_isha = times.isha

    safe_asr = (times.dhuhr + safe_sunset) / 2.0 if math.isnan(times.asr) else times.asr

    return _SolarTimes(
        fajr=adjusted_fajr,
        sunrise=safe_sunrise,
        dhuhr=times.dhuhr,
        asr=safe_asr,
        sunset=safe_sunset,
        maghrib=safe_maghrib,
        isha=adjusted_isha,
    )


def _round_half_up_kotlin(value: float) -> int:
    # Matches Kotlin Double.roundToLong() (Math.floor(x + 0.5))
    return int(math.floor(value + 0.5))


def _solar_hours_to_dt(
    solar_hours: float,
    longitude: float,
    utc_midnight: datetime,
    tz_info: ZoneInfo,
    offset_minutes: int = 0,
) -> datetime:
    utc_hours = solar_hours - longitude / 15.0
    total_minutes = _round_half_up_kotlin(utc_hours * 60.0) + offset_minutes
    exact_utc = utc_midnight + timedelta(minutes=total_minutes)
    return exact_utc.astimezone(tz_info)


def calculate_prayer_times(
    target_date: date,
    latitude: float,
    longitude: float,
    tz_name: str | ZoneInfo,
    method: CalculationMethod = CalculationMethod.JAKIM,
    asr_method: AsrMethod = AsrMethod.STANDARD,
    high_latitude_rule: HighLatitudeRule = HighLatitudeRule.MIDDLE_OF_THE_NIGHT,
    elevation_meters: float = 0.0,
) -> DailyPrayerTimes:
    """Calculates all six daily prayer schedule timestamps for the given date and coordinates."""
    if not (-90.0 <= latitude <= 90.0):
        raise ValueError("Latitude must be between -90 and 90 degrees")
    if not (-180.0 <= longitude <= 180.0):
        raise ValueError("Longitude must be between -180 and 180 degrees")

    tz_info = tz_name if isinstance(tz_name, ZoneInfo) else ZoneInfo(tz_name)
    j_date = _julian_date(target_date.year, target_date.month, target_date.day) - longitude / 360.0
    rise_set_angle = _SUNRISE_SUNSET_ANGLE + 0.0347 * math.sqrt(max(0.0, elevation_meters))

    times = _SolarTimes(5.0, 6.0, 12.0, 13.0, 18.0, 18.0, 18.0)
    for _ in range(_REFINEMENT_ITERATIONS):
        fajr = _sun_angle_time(j_date, latitude, method.fajr_angle, _day_portion(times.fajr, 5.0), ccw=True)
        sunrise = _sun_angle_time(j_date, latitude, rise_set_angle, _day_portion(times.sunrise, 6.0), ccw=True)
        dhuhr = _mid_day(j_date, _day_portion(times.dhuhr, 12.0))
        asr = _asr_time(j_date, latitude, asr_method.shadow_factor, _day_portion(times.asr, 13.0))
        sunset = _sun_angle_time(j_date, latitude, rise_set_angle, _day_portion(times.sunset, 18.0), ccw=False)
        maghrib = sunset
        if method.isha_interval_minutes is not None:
            isha = sunset + method.isha_interval_minutes / 60.0
        else:
            isha = _sun_angle_time(
                j_date,
                latitude,
                method.isha_angle if method.isha_angle is not None else 17.0,
                _day_portion(times.isha, 18.0),
                ccw=False,
            )
        times = _SolarTimes(fajr, sunrise, dhuhr, asr, sunset, maghrib, isha)

    adjusted = _adjust_high_latitudes(times, method, high_latitude_rule)
    utc_midnight = datetime(target_date.year, target_date.month, target_date.day, tzinfo=timezone.utc)

    return DailyPrayerTimes(
        date=target_date,
        fajr=_solar_hours_to_dt(adjusted.fajr, longitude, utc_midnight, tz_info, method.fajr_offset_minutes),
        sunrise=_solar_hours_to_dt(adjusted.sunrise, longitude, utc_midnight, tz_info, method.sunrise_offset_minutes),
        dhuhr=_solar_hours_to_dt(adjusted.dhuhr, longitude, utc_midnight, tz_info, method.dhuhr_offset_minutes),
        asr=_solar_hours_to_dt(adjusted.asr, longitude, utc_midnight, tz_info, method.asr_offset_minutes),
        maghrib=_solar_hours_to_dt(adjusted.maghrib, longitude, utc_midnight, tz_info, method.maghrib_offset_minutes),
        isha=_solar_hours_to_dt(adjusted.isha, longitude, utc_midnight, tz_info, method.isha_offset_minutes),
    )


def resolve_next_prayer(
    now: datetime,
    today_times: DailyPrayerTimes,
    tomorrow_times: DailyPrayerTimes,
) -> PrayerScheduleState:
    entries = today_times.as_ordered_list()
    for idx, (ptype, ptime) in enumerate(entries):
        if ptime > now:
            current_type = entries[idx - 1][0] if idx > 0 else PrayerType.ISHA
            remaining = max(timedelta(0), ptime - now)
            return PrayerScheduleState(
                today_times=today_times,
                current_prayer=current_type,
                next_prayer=ptype,
                next_prayer_time=ptime,
                is_next_prayer_tomorrow=False,
                time_remaining=remaining,
            )

    next_time = tomorrow_times.fajr
    remaining = max(timedelta(0), next_time - now)
    return PrayerScheduleState(
        today_times=today_times,
        current_prayer=PrayerType.ISHA,
        next_prayer=PrayerType.FAJR,
        next_prayer_time=next_time,
        is_next_prayer_tomorrow=True,
        time_remaining=remaining,
    )


def format_countdown(duration: timedelta, language: AppLanguage = AppLanguage.MALAY) -> str:
    prefix = "dlm" if language == AppLanguage.MALAY else "in"
    hour_unit = "j" if language == AppLanguage.MALAY else "h"
    total_seconds = max(0, int(duration.total_seconds()))
    if total_seconds < 60:
        return f"{prefix} <1m"
    total_minutes = (total_seconds + 30) // 60
    hours = total_minutes // 60
    minutes = total_minutes % 60
    if hours > 0 and minutes > 0:
        return f"{prefix} {hours}{hour_unit} {minutes}m"
    if hours > 0:
        return f"{prefix} {hours}{hour_unit}"
    return f"{prefix} {minutes}m"


def compute_progress_percent(period_start: datetime, period_end: datetime, now: datetime) -> int:
    total = (period_end - period_start).total_seconds()
    if total <= 0:
        return 0
    elapsed = (now - period_start).total_seconds()
    pct = int(round((elapsed / total) * 100.0))
    return max(0, min(100, pct))


def format_prayer_time(dt: datetime, use_24h: bool, language: AppLanguage = AppLanguage.MALAY) -> str:
    if use_24h:
        return dt.strftime("%H:%M")
    hour_12 = dt.hour % 12 or 12
    minute = f"{dt.minute:02d}"
    suffix = "PM" if dt.hour >= 12 else "AM"
    if language == AppLanguage.MALAY:
        suffix = "PTG" if dt.hour >= 12 else "PG"
    return f"{hour_12}:{minute} {suffix}"


def distance_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    phi1 = _deg_to_rad(lat1)
    phi2 = _deg_to_rad(lat2)
    d_phi = _deg_to_rad(lat2 - lat1)
    d_lambda = _deg_to_rad(lon2 - lon1)
    s_phi = math.sin(d_phi / 2.0)
    s_lam = math.sin(d_lambda / 2.0)
    a = s_phi * s_phi + math.cos(phi1) * math.cos(phi2) * s_lam * s_lam
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return _EARTH_RADIUS_METERS * c


def should_accept_location_update(
    previous: Optional[UserLocation],
    new_lat: float,
    new_lon: float,
    min_distance_m: float = 3000.0,
) -> bool:
    if previous is None or not previous.city_name.strip():
        return True
    return distance_meters(previous.latitude, previous.longitude, new_lat, new_lon) >= min_distance_m
