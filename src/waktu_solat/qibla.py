"""Pure-Python great-circle Qibla bearing and distance calculator matching `QiblaCalculator.kt`."""

from __future__ import annotations

import math

from .models import AppLanguage

KAABA_LATITUDE = 21.422487
KAABA_LONGITUDE = 39.826206
EARTH_RADIUS_KM = 6371.0088


def normalize_degrees(degrees: float) -> float:
    result = degrees % 360.0
    if result < 0.0:
        result += 360.0
    return result


def calculate_bearing(latitude: float, longitude: float) -> float:
    phi1 = math.radians(latitude)
    phi2 = math.radians(KAABA_LATITUDE)
    delta_lambda = math.radians(KAABA_LONGITUDE - longitude)

    y = math.sin(delta_lambda) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(delta_lambda)
    return normalize_degrees(math.degrees(math.atan2(y, x)))


def calculate_distance_km(latitude: float, longitude: float) -> float:
    phi1 = math.radians(latitude)
    phi2 = math.radians(KAABA_LATITUDE)
    d_phi = math.radians(KAABA_LATITUDE - latitude)
    d_lambda = math.radians(KAABA_LONGITUDE - longitude)

    s_phi = math.sin(d_phi / 2.0)
    s_lam = math.sin(d_lambda / 2.0)
    a = s_phi * s_phi + math.cos(phi1) * math.cos(phi2) * s_lam * s_lam
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return EARTH_RADIUS_KM * c


def relative_angle(qibla_bearing: float, device_azimuth: float) -> float:
    diff = normalize_degrees(qibla_bearing) - normalize_degrees(device_azimuth)
    while diff > 180.0:
        diff -= 360.0
    while diff <= -180.0:
        diff += 360.0
    return diff


def is_aligned(
    qibla_bearing: float,
    device_azimuth: float,
    tolerance_degrees: float = 5.0,
) -> bool:
    return abs(relative_angle(qibla_bearing, device_azimuth)) <= tolerance_degrees


def cardinal_direction(bearing: float, language: AppLanguage = AppLanguage.MALAY) -> str:
    labels = (
        ("U", "TL", "T", "TG", "S", "BD", "B", "BL")
        if language == AppLanguage.MALAY
        else ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
    )
    index = int((normalize_degrees(bearing) + 22.5) / 45.0) % 8
    return labels[index]
