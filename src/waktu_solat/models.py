"""Core enums and data classes matching Android Waktu Solat v1.8.1."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from typing import Optional


class AppLanguage(Enum):
    MALAY = "ms"
    ENGLISH = "en"

    @classmethod
    def from_code(cls, value: Optional[str]) -> "AppLanguage":
        if value and value.strip().lower().startswith("en"):
            return cls.ENGLISH
        return cls.MALAY


class PrayerType(Enum):
    FAJR = ("Subuh", "Subuh", "Fajr", "Fajr", True)
    SUNRISE = ("Syuruk", "Syuruk", "Sunrise", "Rise", False)
    DHUHR = ("Zohor", "Zohor", "Dhuhr", "Dhuhr", True)
    ASR = ("Asar", "Asar", "Asr", "Asr", True)
    MAGHRIB = ("Maghrib", "Maghr", "Maghrib", "Maghr", True)
    ISHA = ("Isyak", "Isyak", "Isha", "Isha", True)

    def __init__(
        self,
        label_ms: str,
        short_ms: str,
        label_en: str,
        short_en: str,
        is_obligatory: bool,
    ) -> None:
        self.label_ms = label_ms
        self.short_ms = short_ms
        self.label_en = label_en
        self.short_en = short_en
        self.is_obligatory = is_obligatory

    def label(self, language: AppLanguage = AppLanguage.MALAY, short: bool = False) -> str:
        if language == AppLanguage.MALAY:
            return self.short_ms if short else self.label_ms
        return self.short_en if short else self.label_en


class AsrMethod(Enum):
    STANDARD = (1.0, "Standard (Syafi'i / Maliki / Hanbali)", "Standard (Shafi'i / Maliki / Hanbali)")
    HANAFI = (2.0, "Hanafi", "Hanafi")

    def __init__(self, shadow_factor: float, label_ms: str, label_en: str) -> None:
        self.shadow_factor = shadow_factor
        self.label_ms = label_ms
        self.label_en = label_en

    def label(self, language: AppLanguage = AppLanguage.MALAY) -> str:
        return self.label_ms if language == AppLanguage.MALAY else self.label_en

    @classmethod
    def from_name(cls, name: Optional[str]) -> "AsrMethod":
        if name and name.strip().upper() == "HANAFI":
            return cls.HANAFI
        return cls.STANDARD


class HighLatitudeRule(Enum):
    MIDDLE_OF_THE_NIGHT = ("Pertengahan Malam", "Middle of the Night")
    SEVENTH_OF_THE_NIGHT = ("Sepertujuh Malam", "Seventh of the Night")
    TWILIGHT_ANGLE = ("Sudut Senja", "Twilight Angle")
    NONE = ("Tiada (Auto jika kutub)", "None (Auto if polar)")

    def __init__(self, label_ms: str, label_en: str) -> None:
        self.label_ms = label_ms
        self.label_en = label_en

    def label(self, language: AppLanguage = AppLanguage.MALAY) -> str:
        return self.label_ms if language == AppLanguage.MALAY else self.label_en

    @classmethod
    def from_name(cls, name: Optional[str]) -> "HighLatitudeRule":
        if name:
            upper = name.strip().upper()
            for item in cls:
                if item.name == upper:
                    return item
        return cls.MIDDLE_OF_THE_NIGHT


class CalculationMethod(Enum):
    JAKIM = (
        "JAKIM (Malaysia)",
        "JAKIM (Malaysia)",
        "JAKIM",
        18.0,
        18.0,
        None,
        2,
        -1,
        2,
        2,
        2,
        2,
    )
    SINGAPORE = (
        "MUIS (Singapore)",
        "MUIS (Singapura)",
        "MUIS",
        20.0,
        18.0,
        None,
        0,
        0,
        0,
        0,
        0,
        0,
    )
    MWL = (
        "Muslim World League",
        "Liga Dunia Islam (MWL)",
        "MWL",
        18.0,
        17.0,
        None,
        0,
        0,
        0,
        0,
        0,
        0,
    )
    ISNA = (
        "ISNA (North America)",
        "ISNA (Amerika Utara)",
        "ISNA",
        15.0,
        15.0,
        None,
        0,
        0,
        0,
        0,
        0,
        0,
    )
    EGYPT = (
        "Egyptian General Authority",
        "Pihak Berkuasa Mesir",
        "Egypt",
        19.5,
        17.5,
        None,
        0,
        0,
        0,
        0,
        0,
        0,
    )
    MAKKAH = (
        "Umm Al-Qura (Makkah)",
        "Umm Al-Qura (Makkah)",
        "Makkah",
        18.5,
        None,
        90,
        0,
        0,
        0,
        0,
        0,
        0,
    )
    KARACHI = (
        "University of Islamic Sciences, Karachi",
        "Universiti Sains Islam, Karachi",
        "Karachi",
        18.0,
        18.0,
        None,
        0,
        0,
        0,
        0,
        0,
        0,
    )
    TURKEY = (
        "Diyanet (Turkey)",
        "Diyanet (Turki)",
        "Diyanet",
        18.0,
        17.0,
        None,
        0,
        0,
        0,
        0,
        0,
        0,
    )

    def __init__(
        self,
        display_name: str,
        display_name_ms: str,
        short_name: str,
        fajr_angle: float,
        isha_angle: Optional[float],
        isha_interval_minutes: Optional[int],
        fajr_offset_minutes: int,
        sunrise_offset_minutes: int,
        dhuhr_offset_minutes: int,
        asr_offset_minutes: int,
        maghrib_offset_minutes: int,
        isha_offset_minutes: int,
    ) -> None:
        self.display_name = display_name
        self.display_name_ms = display_name_ms
        self.short_name = short_name
        self.fajr_angle = fajr_angle
        self.isha_angle = isha_angle
        self.isha_interval_minutes = isha_interval_minutes
        self.fajr_offset_minutes = fajr_offset_minutes
        self.sunrise_offset_minutes = sunrise_offset_minutes
        self.dhuhr_offset_minutes = dhuhr_offset_minutes
        self.asr_offset_minutes = asr_offset_minutes
        self.maghrib_offset_minutes = maghrib_offset_minutes
        self.isha_offset_minutes = isha_offset_minutes

    def label(self, language: AppLanguage = AppLanguage.MALAY) -> str:
        return self.display_name_ms if language == AppLanguage.MALAY else self.display_name

    @classmethod
    def from_name(cls, name: Optional[str], default: "CalculationMethod" = None) -> "CalculationMethod":
        fallback = default or cls.JAKIM
        if not name:
            return fallback
        upper = name.strip().upper()
        for item in cls:
            if item.name == upper:
                return item
        return fallback

    @classmethod
    def default_for_country_code(cls, country_code: Optional[str]) -> "CalculationMethod":
        normalized = (country_code or "").strip().upper()
        if not normalized:
            return cls.JAKIM
        if normalized == "MY":
            return cls.JAKIM
        if normalized in ("SG", "ID", "BN"):
            return cls.SINGAPORE
        if normalized in ("US", "CA"):
            return cls.ISNA
        if normalized in ("SA", "AE", "QA", "KW", "BH", "OM", "YE"):
            return cls.MAKKAH
        if normalized in ("EG", "SD", "LY", "LB", "SY", "JO", "PS", "IQ"):
            return cls.EGYPT
        if normalized in ("PK", "IN", "BD", "AF"):
            return cls.KARACHI
        if normalized == "TR":
            return cls.TURKEY
        return cls.MWL


@dataclass(frozen=True)
class UserLocation:
    latitude: float
    longitude: float
    city_name: str
    timezone_name: str = "Asia/Kuala_Lumpur"
    country_code: str = ""
    is_manual: bool = False

    def display_label(self) -> str:
        if self.city_name.strip():
            return self.city_name.strip()
        lat_dir = "N" if self.latitude >= 0 else "S"
        lon_dir = "E" if self.longitude >= 0 else "W"
        return f"{abs(self.latitude):.2f}°{lat_dir}, {abs(self.longitude):.2f}°{lon_dir}"


@dataclass(frozen=True)
class DailyPrayerTimes:
    date: date
    fajr: datetime
    sunrise: datetime
    dhuhr: datetime
    asr: datetime
    maghrib: datetime
    isha: datetime

    def as_ordered_list(self) -> list[tuple[PrayerType, datetime]]:
        return [
            (PrayerType.FAJR, self.fajr),
            (PrayerType.SUNRISE, self.sunrise),
            (PrayerType.DHUHR, self.dhuhr),
            (PrayerType.ASR, self.asr),
            (PrayerType.MAGHRIB, self.maghrib),
            (PrayerType.ISHA, self.isha),
        ]

    def time_for(self, prayer_type: PrayerType) -> datetime:
        mapping = {
            PrayerType.FAJR: self.fajr,
            PrayerType.SUNRISE: self.sunrise,
            PrayerType.DHUHR: self.dhuhr,
            PrayerType.ASR: self.asr,
            PrayerType.MAGHRIB: self.maghrib,
            PrayerType.ISHA: self.isha,
        }
        return mapping[prayer_type]


DEFAULT_LOCATION = UserLocation(
    latitude=3.1390,
    longitude=101.6869,
    city_name="Kuala Lumpur, MY",
    timezone_name="Asia/Kuala_Lumpur",
    country_code="MY",
    is_manual=False,
)

OFFLINE_CITIES: tuple[UserLocation, ...] = (
    UserLocation(3.1390, 101.6869, "Kuala Lumpur, MY", "Asia/Kuala_Lumpur", "MY"),
    UserLocation(2.8400, 101.8300, "Nilai, MY", "Asia/Kuala_Lumpur", "MY"),
    UserLocation(2.9264, 101.6964, "Putrajaya, MY", "Asia/Kuala_Lumpur", "MY"),
    UserLocation(1.4927, 103.7414, "Johor Bahru, MY", "Asia/Kuala_Lumpur", "MY"),
    UserLocation(5.4141, 100.3288, "Penang, MY", "Asia/Kuala_Lumpur", "MY"),
    UserLocation(5.9804, 116.0735, "Kota Kinabalu, MY", "Asia/Kuching", "MY"),
    UserLocation(1.5533, 110.3592, "Kuching, MY", "Asia/Kuching", "MY"),
    UserLocation(1.3521, 103.8198, "Singapore, SG", "Asia/Singapore", "SG"),
    UserLocation(21.4225, 39.8262, "Makkah, SA", "Asia/Riyadh", "SA"),
    UserLocation(24.4672, 39.6112, "Madinah, SA", "Asia/Riyadh", "SA"),
    UserLocation(-6.2088, 106.8456, "Jakarta, ID", "Asia/Jakarta", "ID"),
    UserLocation(51.5074, -0.1278, "London, GB", "Europe/London", "GB"),
    UserLocation(40.7128, -74.0060, "New York, US", "America/New_York", "US"),
    UserLocation(35.6762, 139.6503, "Tokyo, JP", "Asia/Tokyo", "JP"),
    UserLocation(-33.8688, 151.2093, "Sydney, AU", "Australia/Sydney", "AU"),
)
