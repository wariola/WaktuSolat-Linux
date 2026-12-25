"""Persistent XDG JSON configuration store for Waktu Solat Linux."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Optional

from .models import (
    AppLanguage,
    AsrMethod,
    CalculationMethod,
    DEFAULT_LOCATION,
    HighLatitudeRule,
    UserLocation,
)
from .themes import ThemeDefinition, theme_from_name


def get_config_dir() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "waktu-solat"


def get_cache_dir() -> Path:
    xdg = os.environ.get("XDG_CACHE_HOME")
    base = Path(xdg) if xdg else Path.home() / ".cache"
    return base / "waktu-solat"


@dataclass
class AppConfig:
    language: str = "ms"
    theme: str = "EMERALD"
    use_club_names: bool = True
    color_scheme: str = "system"  # system | light | dark
    calculation_method: str = "JAKIM"
    asr_method: str = "STANDARD"
    high_lat_rule: str = "MIDDLE_OF_THE_NIGHT"
    time_format: str = "12h"  # 12h | 24h
    notifications_enabled: bool = True
    play_chime: bool = True
    auto_switch_method: bool = True
    run_in_background: bool = True
    standby_night_red: bool = False
    compact_mode: bool = False
    last_notified_key: str = ""
    latitude: float = DEFAULT_LOCATION.latitude
    longitude: float = DEFAULT_LOCATION.longitude
    city_name: str = DEFAULT_LOCATION.city_name
    timezone_name: str = DEFAULT_LOCATION.timezone_name
    country_code: str = DEFAULT_LOCATION.country_code
    is_manual_location: bool = DEFAULT_LOCATION.is_manual

    def get_language(self) -> AppLanguage:
        return AppLanguage.from_code(self.language)

    def get_theme(self) -> ThemeDefinition:
        return theme_from_name(self.theme)

    def get_method(self) -> CalculationMethod:
        return CalculationMethod.from_name(self.calculation_method)

    def get_asr_method(self) -> AsrMethod:
        return AsrMethod.from_name(self.asr_method)

    def get_high_lat_rule(self) -> HighLatitudeRule:
        return HighLatitudeRule.from_name(self.high_lat_rule)

    def get_location(self) -> UserLocation:
        return UserLocation(
            latitude=self.latitude,
            longitude=self.longitude,
            city_name=self.city_name,
            timezone_name=self.timezone_name,
            country_code=self.country_code,
            is_manual=self.is_manual_location,
        )

    def set_location(self, loc: UserLocation) -> None:
        self.latitude = loc.latitude
        self.longitude = loc.longitude
        self.city_name = loc.city_name
        self.timezone_name = loc.timezone_name
        self.country_code = loc.country_code
        self.is_manual_location = loc.is_manual

    @property
    def use_24h(self) -> bool:
        return self.time_format == "24h"

    def save(self, config_path: Optional[Path] = None) -> Path:
        target = config_path or (get_config_dir() / "config.json")
        target.parent.mkdir(parents=True, exist_ok=True)
        # Keep legacy theme keys migrated when written
        self.theme = self.get_theme().key
        tmp = target.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        tmp.replace(target)
        return target

    @classmethod
    def load(cls, config_path: Optional[Path] = None) -> "AppConfig":
        target = config_path or (get_config_dir() / "config.json")
        if not target.is_file():
            return cls()
        try:
            raw = json.loads(target.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return cls()
            valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
            filtered = {k: v for k, v in raw.items() if k in valid_fields}
            cfg = cls(**filtered)
            cfg.theme = theme_from_name(cfg.theme).key
            if cfg.color_scheme not in ("system", "light", "dark"):
                cfg.color_scheme = "system"
            if cfg.time_format not in ("12h", "24h"):
                cfg.time_format = "12h"
            return cfg
        except Exception:
            return cls()
