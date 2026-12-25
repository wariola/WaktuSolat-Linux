"""Libadwaita application lifecycle, CLI flags, desktop notifications, and minute scheduler."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta
from typing import Optional
from zoneinfo import ZoneInfo

from . import APP_ID
from .calculator import calculate_prayer_times, format_prayer_time, resolve_next_prayer
from .chime import play_notification_chime
from .config import AppConfig, get_cache_dir
from .i18n import tr
from .portals import build_dedupe_key, find_due_obligatory_prayer
from .themes import build_gtk_css, register_local_fonts
from .window import create_main_window


def main(argv: Optional[list[str]] = None) -> int:
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, Gdk, Gio, GLib, Gtk

    register_local_fonts()

    class WaktuSolatApplication(Adw.Application):
        def __init__(self) -> None:
            super().__init__(
                application_id=APP_ID,
                flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
            )
            self._config = AppConfig.load()
            self._window = None
            self._css_provider = Gtk.CssProvider()
            self._tick_id: Optional[int] = None
            self._hold_guard = False

            self.add_main_option(
                "widget", ord("w"), GLib.OptionFlags.NONE, GLib.OptionArg.NONE,
                "Launch in compact desktop widget mode", None,
            )
            self.add_main_option(
                "qibla", ord("q"), GLib.OptionFlags.NONE, GLib.OptionArg.NONE,
                "Open Qibla compass directly", None,
            )
            self.add_main_option(
                "standby", ord("s"), GLib.OptionFlags.NONE, GLib.OptionArg.NONE,
                "Launch StandBy desk clock directly", None,
            )
            self.add_main_option(
                "background", ord("b"), GLib.OptionFlags.NONE, GLib.OptionArg.NONE,
                "Run silently in the background for prayer alerts", None,
            )

        def do_startup(self) -> None:
            Adw.Application.do_startup(self)
            display = Gdk.Display.get_default()
            if display is not None:
                Gtk.StyleContext.add_provider_for_display(
                    display,
                    self._css_provider,
                    Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
                )

            style_mgr = Adw.StyleManager.get_default()
            style_mgr.connect("notify::dark", lambda _m, _p: self._apply_theme_and_refresh())
            if style_mgr.find_property("accent-color") is not None:
                style_mgr.connect("notify::accent-color", lambda _m, _p: self._apply_theme_and_refresh())

            # App actions (used by desktop notifications & launcher)
            act_activate = Gio.SimpleAction.new("activate", None)
            act_activate.connect("activate", lambda _a, _p: self._ensure_window().present())
            self.add_action(act_activate)

            act_dismiss = Gio.SimpleAction.new("dismiss-notification", None)
            act_dismiss.connect("activate", lambda _a, _p: self.withdraw_notification("prayer-alert"))
            self.add_action(act_dismiss)

            act_qibla = Gio.SimpleAction.new("open-qibla", None)
            act_qibla.connect("activate", lambda _a, _p: (self._ensure_window().show_qibla(), self._ensure_window().present()))
            self.add_action(act_qibla)

            act_standby = Gio.SimpleAction.new("open-standby", None)
            act_standby.connect("activate", lambda _a, _p: (self._ensure_window().show_standby(), self._ensure_window().present()))
            self.add_action(act_standby)

            act_quit = Gio.SimpleAction.new("quit", None)
            act_quit.connect("activate", lambda _a, _p: self.quit())
            self.add_action(act_quit)

            self._apply_color_scheme()
            self._apply_theme_css()
            if self._tick_id is None:
                self._tick_id = GLib.timeout_add_seconds(1, self._on_tick)

        def do_activate(self) -> None:
            win = self._ensure_window()
            win.present()

        def do_command_line(self, command_line) -> int:
            opts = command_line.get_options_dict()
            background = opts.contains("background")
            if background and not self._hold_guard:
                self.hold()
                self._hold_guard = True
            if background:
                self._check_prayer_notification()
                return 0

            win = self._ensure_window()
            if opts.contains("widget"):
                win.set_compact_mode(True)
            elif opts.contains("qibla"):
                win.show_qibla()
            elif opts.contains("standby"):
                win.show_standby()
            win.present()
            return 0

        def _ensure_window(self):
            if self._window is None:
                self._window = create_main_window(
                    app=self,
                    config=self._config,
                    get_theme_context=self._get_theme_context,
                    on_config_changed=self._on_config_changed,
                    on_test_notification=self._send_test_notification,
                )
            return self._window

        def _get_theme_context(self) -> tuple[bool, Optional[tuple[float, float, float]]]:
            style_mgr = Adw.StyleManager.get_default()
            is_dark = bool(style_mgr.get_dark())
            accent_rgb = None
            if hasattr(style_mgr, "get_system_supports_accent_colors") and hasattr(style_mgr, "get_accent_color_rgba"):
                try:
                    if style_mgr.get_system_supports_accent_colors():
                        rgba = style_mgr.get_accent_color_rgba()
                        if rgba is not None:
                            accent_rgb = (rgba.red, rgba.green, rgba.blue)
                except Exception:
                    accent_rgb = None
            return is_dark, accent_rgb

        def _apply_color_scheme(self) -> None:
            style_mgr = Adw.StyleManager.get_default()
            scheme_map = {
                "system": Adw.ColorScheme.DEFAULT,
                "light": Adw.ColorScheme.FORCE_LIGHT,
                "dark": Adw.ColorScheme.FORCE_DARK,
            }
            style_mgr.set_color_scheme(scheme_map.get(self._config.color_scheme, Adw.ColorScheme.DEFAULT))

        def _apply_theme_css(self) -> None:
            is_dark, accent_rgb = self._get_theme_context()
            css = build_gtk_css(self._config.get_theme(), is_dark, accent_rgb)
            if hasattr(self._css_provider, "load_from_string"):
                self._css_provider.load_from_string(css)
            else:
                self._css_provider.load_from_data(css.encode("utf-8"))

        def _apply_theme_and_refresh(self) -> None:
            self._apply_theme_css()
            if self._window is not None:
                self._window.refresh_now()

        def _on_config_changed(self) -> None:
            self._config.save()
            if self._config.run_in_background and not self._hold_guard:
                self.hold()
                self._hold_guard = True
            elif not self._config.run_in_background and self._hold_guard:
                self.release()
                self._hold_guard = False
            self._apply_color_scheme()
            self._apply_theme_and_refresh()

        def _on_tick(self) -> bool:
            if self._window is not None and self._window.get_visible():
                self._window.refresh_now()
            self._check_prayer_notification()
            return True

        def _check_prayer_notification(self) -> None:
            if not self._config.notifications_enabled:
                return
            loc = self._config.get_location()
            tz = ZoneInfo(loc.timezone_name)
            now = datetime.now(tz)
            today = now.date()
            method = self._config.get_method()
            asr = self._config.get_asr_method()
            hl = self._config.get_high_lat_rule()

            today_times = calculate_prayer_times(today, loc.latitude, loc.longitude, tz, method, asr, hl)
            due = find_due_obligatory_prayer(now, today_times.as_ordered_list())
            if due is None:
                return
            ptype, ptime = due
            key = build_dedupe_key(today, ptype)
            if self._config.last_notified_key == key:
                return

            tomorrow_times = calculate_prayer_times(today + timedelta(days=1), loc.latitude, loc.longitude, tz, method, asr, hl)
            next_state = resolve_next_prayer(now + timedelta(seconds=1), today_times, tomorrow_times)
            lang = self._config.get_language()
            title = tr("notif_prayer_title", lang, prayer=ptype.label(lang))
            body = tr(
                "notif_prayer_body",
                lang,
                prayer=ptype.label(lang),
                time=format_prayer_time(ptime, self._config.use_24h, lang),
                city=loc.display_label(),
                next_prayer=next_state.next_prayer.label(lang),
                next_time=format_prayer_time(next_state.next_prayer_time, self._config.use_24h, lang),
            )
            self._send_desktop_notification(title, body)
            self._config.last_notified_key = key
            self._config.save()

        def _send_test_notification(self) -> None:
            lang = self._config.get_language()
            self._send_desktop_notification(tr("notif_test_title", lang), tr("notif_test_body", lang))

        def _send_desktop_notification(self, title: str, body: str) -> None:
            lang = self._config.get_language()
            notif = Gio.Notification.new(title)
            notif.set_body(body)
            notif.set_priority(Gio.NotificationPriority.HIGH)
            notif.set_default_action("app.activate")
            notif.add_button(tr("notif_dismiss", lang), "app.dismiss-notification")
            self.send_notification("prayer-alert", notif)
            if self._config.play_chime:
                play_notification_chime(get_cache_dir())

    app = WaktuSolatApplication()
    return app.run(argv if argv is not None else sys.argv)
