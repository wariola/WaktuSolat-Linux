"""GTK4 / Libadwaita smoke tests (mandatory when REQUIRE_GTK_TESTS=1, e.g. in GitHub Actions CI)."""

import os
import unittest
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

REQUIRE_GTK = os.environ.get("REQUIRE_GTK_TESTS") == "1"

try:
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, Gtk

    GTK_AVAILABLE = True
except Exception as exc:
    GTK_AVAILABLE = False
    GTK_ERROR = str(exc)


@unittest.skipIf(not GTK_AVAILABLE and not REQUIRE_GTK, "GTK4/Libadwaita typelibs not installed locally")
class GtkSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not GTK_AVAILABLE:
            raise RuntimeError(f"REQUIRE_GTK_TESTS=1 but GTK4/Libadwaita unavailable: {GTK_ERROR}")
        Adw.init()

    def test_all_28_theme_stylesheets_parse_without_errors(self) -> None:
        from waktu_solat.themes import THEMES, build_gtk_css

        for theme in THEMES:
            for is_dark in (False, True):
                errors = []
                provider = Gtk.CssProvider()
                provider.connect("parsing-error", lambda _p, _sec, err, e=errors: e.append(str(err)))
                css = build_gtk_css(theme, is_dark, accent_rgb=(0.2, 0.5, 0.9) if theme.key == "DYNAMIC" else None)
                if hasattr(provider, "load_from_string"):
                    provider.load_from_string(css)
                else:
                    provider.load_from_data(css.encode("utf-8"))
                self.assertEqual(errors, [], f"GTK4 CSS parse errors in {theme.key}/dark={is_dark}: {errors}")

    def test_all_views_and_main_window_instantiate_cleanly(self) -> None:
        from waktu_solat.calculator import calculate_prayer_times, resolve_next_prayer
        from waktu_solat.config import AppConfig
        from waktu_solat.dot_matrix import create_dot_matrix_widget
        from waktu_solat.models import AppLanguage, CalculationMethod
        from waktu_solat.qibla_view import create_qibla_view
        from waktu_solat.standby_view import create_standby_view
        from waktu_solat.themes import THEMES, resolve_palette
        from waktu_solat.widget_view import create_compact_widget_view
        from waktu_solat.window import create_main_window

        cfg = AppConfig()
        loc = cfg.get_location()
        tz = ZoneInfo(loc.timezone_name)
        now = datetime(2026, 12, 25, 15, 30, tzinfo=tz)
        today = calculate_prayer_times(now.date(), loc.latitude, loc.longitude, tz, CalculationMethod.JAKIM)
        tomorrow = calculate_prayer_times(now.date() + timedelta(days=1), loc.latitude, loc.longitude, tz, CalculationMethod.JAKIM)
        state = resolve_next_prayer(now, today, tomorrow)
        theme = cfg.get_theme()
        palette = resolve_palette(theme, True)

        dm = create_dot_matrix_widget(28)
        dm.set_clock("4:31 PM", "#FFFFFF")

        qv = create_qibla_view()
        qv.update(loc, AppLanguage.MALAY, palette, True)

        sb = create_standby_view(lambda: None, lambda: None, lambda: None)
        sb.update(now, loc, state, today.dhuhr, AppLanguage.MALAY, False, theme, palette, False, False)
        sb.update(now, loc, state, today.dhuhr, AppLanguage.ENGLISH, True, THEMES[5], palette, True, True)

        cv = create_compact_widget_view(lambda: None, lambda: None)
        cv.update(now, loc, state, today.dhuhr, AppLanguage.MALAY, False, THEMES[5], palette)

        app = Adw.Application(application_id="io.github.wariola.prayertimes.test")
        app.register(None)
        win = create_main_window(
            app=app,
            config=cfg,
            get_theme_context=lambda: (True, None),
            on_config_changed=lambda: None,
            on_test_notification=lambda: None,
        )
        win.show_qibla()
        win.show_standby(fullscreen=False)
        win.set_compact_mode(True)
        win.set_compact_mode(False)
        win.destroy()


if __name__ == "__main__":
    unittest.main()
