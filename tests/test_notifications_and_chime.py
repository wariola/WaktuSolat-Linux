"""Unit tests for prayer notification detection, WAV chime synthesis, and XDG JSON config."""

import io
import tempfile
import unittest
import wave
from datetime import date, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from waktu_solat.calculator import calculate_prayer_times
from waktu_solat.chime import SAMPLE_RATE, ensure_chime_wav, generate_chime_wav_bytes
from waktu_solat.config import AppConfig
from waktu_solat.models import CalculationMethod, PrayerType
from waktu_solat.portals import build_dedupe_key, find_due_obligatory_prayer


class NotificationsAndChimeTests(unittest.TestCase):
    def test_triggers_obligatory_prayers_and_skips_sunrise(self) -> None:
        times = calculate_prayer_times(
            date(2026, 12, 8), 3.1390, 101.6869, ZoneInfo("Asia/Kuala_Lumpur"), CalculationMethod.JAKIM
        )
        schedule = times.as_ordered_list()
        due_dhuhr = find_due_obligatory_prayer(times.dhuhr + timedelta(minutes=1), schedule)
        self.assertIsNotNone(due_dhuhr)
        self.assertEqual(due_dhuhr[0], PrayerType.DHUHR)

        self.assertIsNone(find_due_obligatory_prayer(times.sunrise + timedelta(minutes=1), schedule))
        self.assertIsNone(find_due_obligatory_prayer(times.dhuhr + timedelta(minutes=30), schedule))
        self.assertEqual(build_dedupe_key(date(2026, 12, 8), PrayerType.ASR), "2026-12-08:ASR")

    def test_chime_wav_format_valid(self) -> None:
        data = generate_chime_wav_bytes()
        with wave.open(io.BytesIO(data), "rb") as wf:
            self.assertEqual(wf.getnchannels(), 1)
            self.assertEqual(wf.getsampwidth(), 2)
            self.assertEqual(wf.getframerate(), SAMPLE_RATE)
            self.assertGreater(wf.getnframes(), 10_000)

        with tempfile.TemporaryDirectory() as tmp:
            wav_path = ensure_chime_wav(Path(tmp))
            self.assertTrue(wav_path.is_file())
            self.assertGreater(wav_path.stat().st_size, 20_000)

    def test_config_roundtrip_and_legacy_migration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            cfg = AppConfig(theme="HTC_SENSE", language="en", standby_night_red=True, city_name="London, GB")
            cfg.save(cfg_path)
            loaded = AppConfig.load(cfg_path)
            self.assertEqual(loaded.theme, "HYPER_OS")
            self.assertEqual(loaded.language, "en")
            self.assertTrue(loaded.standby_night_red)
            self.assertEqual(loaded.city_name, "London, GB")


if __name__ == "__main__":
    unittest.main()
