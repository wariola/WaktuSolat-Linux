"""Unit tests for prayer-time calculation, next-prayer resolver, Hijri dates, and travel distance."""

import unittest
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from waktu_solat.calculator import (
    calculate_prayer_times,
    compute_progress_percent,
    distance_meters,
    format_countdown,
    resolve_next_prayer,
    should_accept_location_update,
)
from waktu_solat.hijri import format_hijri, gregorian_to_hijri
from waktu_solat.models import (
    AppLanguage,
    AsrMethod,
    CalculationMethod,
    HighLatitudeRule,
    PrayerType,
    UserLocation,
)


class CalculatorTests(unittest.TestCase):
    def _assert_within_minutes(self, expected: time, actual: datetime, tolerance: int) -> None:
        exp_mins = expected.hour * 60 + expected.minute
        act_mins = actual.hour * 60 + actual.minute
        diff = abs(exp_mins - act_mins)
        self.assertLessEqual(diff, tolerance, f"Expected ~{expected} (±{tolerance}m), got {actual.time()} (diff={diff}m)")

    def test_makkah_umm_al_qura(self) -> None:
        times = calculate_prayer_times(
            date(2025, 3, 21), 21.4225, 39.8262, "Asia/Riyadh", CalculationMethod.MAKKAH, AsrMethod.STANDARD
        )
        self._assert_within_minutes(time(5, 10), times.fajr, 4)
        self._assert_within_minutes(time(6, 24), times.sunrise, 3)
        self._assert_within_minutes(time(12, 28), times.dhuhr, 3)
        self._assert_within_minutes(time(15, 50), times.asr, 4)
        self._assert_within_minutes(time(18, 32), times.maghrib, 3)
        self.assertEqual(90, int((times.isha - times.maghrib).total_seconds() // 60))

    def test_new_york_isna_dst(self) -> None:
        times = calculate_prayer_times(
            date(2025, 7, 1), 40.7128, -74.0060, "America/New_York", CalculationMethod.ISNA, AsrMethod.STANDARD
        )
        self._assert_within_minutes(time(3, 54), times.fajr, 4)
        self._assert_within_minutes(time(5, 29), times.sunrise, 3)
        self._assert_within_minutes(time(13, 0), times.dhuhr, 3)
        self._assert_within_minutes(time(17, 4), times.asr, 4)
        self._assert_within_minutes(time(20, 31), times.maghrib, 3)
        self._assert_within_minutes(time(22, 6), times.isha, 4)

    def test_kl_jakim_ihtiyat_offsets(self) -> None:
        times = calculate_prayer_times(
            date(2026, 12, 8), 3.1390, 101.6869, "Asia/Kuala_Lumpur", CalculationMethod.JAKIM
        )
        ordered = [t for _, t in times.as_ordered_list()]
        self.assertEqual(ordered, sorted(ordered))
        self.assertTrue(times.fajr < times.sunrise < times.dhuhr < times.asr < times.maghrib < times.isha)

    def test_singapore_muis_and_london_mwl(self) -> None:
        sg = calculate_prayer_times(
            date(2025, 3, 21), 1.3521, 103.8198, "Asia/Singapore", CalculationMethod.SINGAPORE
        )
        lon = calculate_prayer_times(
            date(2025, 3, 21), 51.5074, -0.1278, "Europe/London", CalculationMethod.MWL
        )
        self.assertTrue(sg.fajr < sg.sunrise < sg.dhuhr < sg.asr < sg.maghrib < sg.isha)
        self.assertTrue(lon.fajr < lon.sunrise < lon.dhuhr < lon.asr < lon.maghrib < lon.isha)

    def test_hanafi_asr_later_than_standard(self) -> None:
        std = calculate_prayer_times(date(2025, 6, 15), 24.8607, 67.0011, "Asia/Karachi", CalculationMethod.KARACHI, AsrMethod.STANDARD)
        han = calculate_prayer_times(date(2025, 6, 15), 24.8607, 67.0011, "Asia/Karachi", CalculationMethod.KARACHI, AsrMethod.HANAFI)
        diff = int((han.asr - std.asr).total_seconds() // 60)
        self.assertTrue(45 <= diff <= 90, f"Expected 45..90m diff, got {diff}m")
        self.assertEqual(std.fajr, han.fajr)
        self.assertEqual(std.dhuhr, han.dhuhr)
        self.assertEqual(std.maghrib, han.maghrib)

    def test_arctic_high_latitude_summer(self) -> None:
        times = calculate_prayer_times(
            date(2025, 6, 21), 69.6492, 18.9553, "Europe/Oslo",
            CalculationMethod.MWL, high_latitude_rule=HighLatitudeRule.MIDDLE_OF_THE_NIGHT,
        )
        self.assertTrue(times.fajr < times.sunrise < times.dhuhr < times.asr < times.maghrib < times.isha)

    def test_hijri_date_malay_and_english(self) -> None:
        y, m, d = gregorian_to_hijri(date(2025, 3, 1))
        self.assertEqual(y, 1446)
        self.assertEqual(m, 9)
        self.assertIn(d, (1, 2))
        ms = format_hijri(date(2025, 3, 1), AppLanguage.MALAY)
        en = format_hijri(date(2025, 3, 1), AppLanguage.ENGLISH)
        self.assertTrue(ms.endswith("H") and "Ramadan" in ms and "1446" in ms, f"Got: {ms}")
        self.assertTrue(en.endswith("AH") and "Ramadan" in en and "1446" in en, f"Got: {en}")

    def test_next_prayer_resolver_rollover_and_countdown(self) -> None:
        tz = ZoneInfo("Asia/Kuala_Lumpur")
        today = calculate_prayer_times(date(2026, 12, 8), 3.1390, 101.6869, tz, CalculationMethod.JAKIM)
        tomorrow = calculate_prayer_times(date(2026, 12, 9), 3.1390, 101.6869, tz, CalculationMethod.JAKIM)

        st_mid = resolve_next_prayer(today.dhuhr + timedelta(minutes=10), today, tomorrow)
        self.assertEqual(st_mid.next_prayer, PrayerType.ASR)
        self.assertFalse(st_mid.is_next_prayer_tomorrow)

        st_late = resolve_next_prayer(today.isha + timedelta(minutes=15), today, tomorrow)
        self.assertEqual(st_late.next_prayer, PrayerType.FAJR)
        self.assertTrue(st_late.is_next_prayer_tomorrow)
        self.assertEqual(st_late.next_prayer_time, tomorrow.fajr)

        self.assertEqual(format_countdown(timedelta(minutes=135), AppLanguage.MALAY), "dlm 2j 15m")
        self.assertEqual(format_countdown(timedelta(minutes=135), AppLanguage.ENGLISH), "in 2h 15m")
        self.assertEqual(format_countdown(timedelta(seconds=20), AppLanguage.MALAY), "dlm <1m")

        start = datetime(2026, 12, 11, 13, 0, tzinfo=tz)
        end = start + timedelta(hours=3)
        self.assertEqual(compute_progress_percent(start, end, start), 0)
        self.assertEqual(compute_progress_percent(start, end, start + timedelta(minutes=90)), 50)
        self.assertEqual(compute_progress_percent(start, end, end + timedelta(minutes=5)), 100)

    def test_distance_and_country_method_mapping(self) -> None:
        kl = UserLocation(3.1390, 101.6869, "Kuala Lumpur, MY", "Asia/Kuala_Lumpur", "MY")
        d = distance_meters(kl.latitude, kl.longitude, 2.9264, 101.6964)
        self.assertTrue(22_000.0 <= d <= 25_000.0, f"Unexpected KL->Putrajaya distance: {d}m")
        self.assertFalse(should_accept_location_update(kl, 3.1435, 101.6869))
        self.assertTrue(should_accept_location_update(kl, 3.1750, 101.6869))
        self.assertEqual(CalculationMethod.default_for_country_code("MY"), CalculationMethod.JAKIM)
        self.assertEqual(CalculationMethod.default_for_country_code("SG"), CalculationMethod.SINGAPORE)
        self.assertEqual(CalculationMethod.default_for_country_code("SA"), CalculationMethod.MAKKAH)
        self.assertEqual(CalculationMethod.default_for_country_code("US"), CalculationMethod.ISNA)
        self.assertEqual(CalculationMethod.default_for_country_code("TR"), CalculationMethod.TURKEY)
        self.assertEqual(CalculationMethod.default_for_country_code("GB"), CalculationMethod.MWL)


if __name__ == "__main__":
    unittest.main()
