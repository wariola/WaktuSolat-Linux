"""Unit tests for 14 v1.8.1 themes, OFL fonts, strict GTK4 CSS, dot-matrix glyphs, and burn-in shift."""

import re
import unittest
from pathlib import Path

from waktu_solat.dot_matrix import ROWS, glyph_for, measure_columns
from waktu_solat.i18n import STRINGS
from waktu_solat.standby_view import compute_burn_in_offset_dp
from waktu_solat.themes import THEMES, build_gtk_css, theme_from_name

ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "data" / "fonts"


class ThemesAndDotMatrixTests(unittest.TestCase):
    def test_exact_14_theme_order_and_legacy_migration(self) -> None:
        expected = [
            "DYNAMIC",
            "CRIMSON_NOIR",
            "GLASS",
            "AUNI_IZZAH",
            "EMERALD",
            "UMAR_PASHA",
            "IBM_CARBON",
            "ONE_UI",
            "ORIGIN_OS",
            "COLOR_OS",
            "HONOR_MAGIC",
            "UBUNTU_YARU",
            "FEDORA_ADWAITA",
            "HYPER_OS",
        ]
        self.assertEqual([t.key for t in THEMES], expected)
        self.assertEqual(theme_from_name("HTC_SENSE").key, "HYPER_OS")
        self.assertEqual(theme_from_name("OBSIDIAN").key, "HYPER_OS")
        self.assertEqual(theme_from_name("DESERT").key, "HONOR_MAGIC")
        self.assertEqual(theme_from_name("SAPPHIRE").key, "FEDORA_ADWAITA")
        self.assertEqual(theme_from_name("ANDALUSIA").key, "UBUNTU_YARU")
        self.assertEqual(theme_from_name("UNKNOWN").key, "EMERALD")

    def test_no_edition_branding_strings_remain(self) -> None:
        for lang_table in STRINGS.values():
            for val in lang_table.values():
                self.assertNotIn("iwani", val.lower())
                self.assertNotIn("wardah", val.lower())

    def test_all_7_ofl_fonts_and_license_exist(self) -> None:
        font_files = [t.font_file for t in THEMES if t.font_file]
        self.assertEqual(len(font_files), 7)
        for fname in font_files:
            fpath = FONT_DIR / fname
            self.assertTrue(fpath.is_file(), f"Missing font file: {fpath}")
            self.assertGreater(fpath.stat().st_size, 10_000)
        lic = FONT_DIR / "OFL-LICENSES.txt"
        self.assertTrue(lic.is_file())
        self.assertGreater(lic.stat().st_size, 1_000)

    def test_strict_gtk4_css_across_all_28_theme_variants(self) -> None:
        forbidden = (
            "backdrop-filter",
            "-webkit-",
            "var(",
            "display:",
            "gap:",
            "transform:",
            "grid-template",
            "box-sizing:",
        )
        for theme in THEMES:
            for is_dark in (False, True):
                css = build_gtk_css(theme, is_dark, accent_rgb=(0.2, 0.5, 0.9) if theme.key == "DYNAMIC" else None)
                self.assertEqual(css.count("{"), css.count("}"), f"Unbalanced braces in {theme.key}/{is_dark}")
                for bad in forbidden:
                    self.assertNotIn(bad, css, f"Forbidden CSS '{bad}' in {theme.key}/{is_dark}")
                # Verify no trailing/empty hex colors
                self.assertIsNone(re.search(r"#[0-9A-Fa-f]{7,}\b", css), f"Invalid >6-digit hex in {theme.key}/{is_dark}")

    def test_dot_matrix_measurements_and_glyphs(self) -> None:
        self.assertEqual(measure_columns(""), 1)
        self.assertEqual(measure_columns("4:31 PM"), 35)
        self.assertEqual(measure_columns("16:31"), 26)
        self.assertEqual(measure_columns("12:05 PTG"), 47)
        self.assertEqual(measure_columns("--:--"), 22)
        for ch in "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            glyph = glyph_for(ch)
            self.assertEqual(len(glyph), ROWS, f"Expected 7 rows for {ch}")
            self.assertTrue(any("#" in row for row in glyph), f"Expected lit dots for {ch}")

    def test_standby_burn_in_offset_bounded(self) -> None:
        for tick in range(0, 60):
            dx, dy = compute_burn_in_offset_dp(tick)
            self.assertTrue(-8.0 <= dx <= 8.0, f"dx out of bounds: {dx}")
            self.assertTrue(-8.0 <= dy <= 8.0, f"dy out of bounds: {dy}")


if __name__ == "__main__":
    unittest.main()
