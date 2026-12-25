"""Unit tests for Qibla great-circle bearing, distance, alignment, and cardinal labels."""

import unittest

from waktu_solat.models import AppLanguage
from waktu_solat.qibla import (
    calculate_bearing,
    calculate_distance_km,
    cardinal_direction,
    is_aligned,
    relative_angle,
)


class QiblaTests(unittest.TestCase):
    def test_major_city_bearings_and_distances(self) -> None:
        self.assertAlmostEqual(calculate_bearing(3.1390, 101.6869), 292.5, delta=0.5)
        self.assertAlmostEqual(calculate_distance_km(3.1390, 101.6869), 6975.0, delta=40.0)
        self.assertAlmostEqual(calculate_bearing(40.7128, -74.0060), 58.5, delta=0.5)
        self.assertAlmostEqual(calculate_bearing(51.5074, -0.1278), 119.0, delta=0.5)
        self.assertAlmostEqual(calculate_bearing(-6.2088, 106.8456), 295.1, delta=0.5)

    def test_wrap_around_and_alignment(self) -> None:
        self.assertAlmostEqual(relative_angle(2.0, 358.0), 4.0, delta=0.001)
        self.assertAlmostEqual(relative_angle(358.0, 2.0), -4.0, delta=0.001)
        self.assertAlmostEqual(relative_angle(180.0, 0.0), 180.0, delta=0.001)
        self.assertTrue(is_aligned(2.0, 359.0, tolerance_degrees=5.0))
        self.assertFalse(is_aligned(20.0, 10.0, tolerance_degrees=5.0))

    def test_cardinals_ms_and_en(self) -> None:
        self.assertEqual(cardinal_direction(292.5, AppLanguage.MALAY), "BL")
        self.assertEqual(cardinal_direction(292.5, AppLanguage.ENGLISH), "NW")
        self.assertEqual(cardinal_direction(359.0, AppLanguage.MALAY), "U")
        self.assertEqual(cardinal_direction(0.0, AppLanguage.ENGLISH), "N")
        self.assertEqual(cardinal_direction(135.0, AppLanguage.MALAY), "TG")
        self.assertEqual(cardinal_direction(135.0, AppLanguage.ENGLISH), "SE")


if __name__ == "__main__":
    unittest.main()
