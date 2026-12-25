"""Main responsive GTK4 / Libadwaita window for Waktu Solat Linux v1.8.1."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Callable, Optional
from zoneinfo import ZoneInfo

from . import APP_VERSION
from .calculator import (
    calculate_prayer_times,
    compute_progress_percent,
    format_countdown,
    format_prayer_time,
    resolve_next_prayer,
)
from .config import AppConfig
from .dot_matrix import create_dot_matrix_widget
from .hijri import format_hijri
from .i18n import tr
from .models import (
    AppLanguage,
    AsrMethod,
    CalculationMethod,
    HighLatitudeRule,
    OFFLINE_CITIES,
    PrayerType,
    UserLocation,
)
from .portals import request_background_portal, request_portal_location
from .qibla_view import create_qibla_view
from .standby_view import create_standby_view
from .themes import THEMES, ThemePalette, resolve_palette
from .widget_view import create_compact_widget_view


def create_main_window(
    app,
    config: AppConfig,
    get_theme_context: Callable[[], tuple[bool, Optional[tuple[float, float, float]]]],
    on_config_changed: Callable[[], None],
    on_test_notification: Callable[[], None],
):
    """Instantiates the Adw.ApplicationWindow containing Schedule, Qibla, StandBy, and Widget modes."""
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, GLib, Gtk

    class MainWindow(Adw.ApplicationWindow):
        def __init__(self) -> None:
            super().__init__(application=app)
            self._config = config
            self._updating_ui = False
            self._is_fullscreen = False
            self._active_page = "schedule"
            self._compact_mode = bool(config.compact_mode)
            self._default_size = (980, 720)
            self._compact_size = (440, 290)

            self.set_title(tr("app_title", config.get_language()))
            self.set_default_size(*(self._compact_size if self._compact_mode else self._default_size))
            self.add_css_class("ws-window")

            self._root_toolbar = Adw.ToolbarView()
            self.set_content(self._root_toolbar)

            # Header bar (hidden in StandBy and Compact Widget modes)
            self._header = Adw.HeaderBar()
            self._header.add_css_class("ws-headerbar")
            self._root_toolbar.add_top_bar(self._header)

            # Mode switcher buttons inside header title
            nav_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            nav_box.add_css_class("linked")
            self._nav_btns: dict[str, Gtk.ToggleButton] = {}
            for key in ("schedule", "qibla", "standby"):
                btn = Gtk.ToggleButton()
                btn.connect("toggled", self._on_nav_toggled, key)
                nav_box.append(btn)
                self._nav_btns[key] = btn
            self._nav_btns["schedule"].set_active(True)
            self._header.set_title_widget(nav_box)

            # Right header controls: Compact Widget + Light/Dark toggle
            self._btn_compact = Gtk.Button()
            self._btn_compact.set_icon_name("window-minimize-symbolic")
            self._btn_compact.connect("clicked", lambda _b: self.set_compact_mode(True))
            self._header.pack_end(self._btn_compact)

            self._btn_scheme = Gtk.Button()
            self._btn_scheme.set_icon_name("weather-clear-night-symbolic")
            self._btn_scheme.connect("clicked", self._on_cycle_color_scheme)
            self._header.pack_end(self._btn_scheme)

            # Left header version badge
            self._ver_badge = Gtk.Label(label=f"v{APP_VERSION}")
            self._ver_badge.add_css_class("ws-pill-badge")
            self._header.pack_start(self._ver_badge)

            # Toast overlay wrapping the view stack
            self._toast_overlay = Adw.ToastOverlay()
            self._root_toolbar.set_content(self._toast_overlay)

            self._stack = Gtk.Stack()
            self._stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
            self._toast_overlay.set_child(self._stack)

            # Page 1: Schedule Dashboard
            self._schedule_scroll = self._build_schedule_page()
            self._stack.add_named(self._schedule_scroll, "schedule")

            # Page 2: Qibla Compass
            qibla_scroll = Gtk.ScrolledWindow()
            qibla_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            self._qibla_view = create_qibla_view()
            qibla_scroll.set_child(self._qibla_view)
            self._stack.add_named(qibla_scroll, "qibla")

            # Page 3: StandBy Desk Clock
            self._standby_view = create_standby_view(
                on_toggle_night_red=self._on_toggle_night_red,
                on_toggle_fullscreen=self._on_toggle_fullscreen,
                on_close=self.exit_standby_mode,
            )
            self._stack.add_named(self._standby_view, "standby")

            # Page 4: Compact Widget Mode
            self._compact_view = create_compact_widget_view(
                on_refresh=self.refresh_now,
                on_expand=lambda: self.set_compact_mode(False),
            )
            self._stack.add_named(self._compact_view, "widget")

            self.connect("close-request", self._on_close_request)
            self._sync_controls_from_config()
            if self._compact_mode:
                self._apply_mode_chrome("widget")
            self.refresh_now()

        def _build_schedule_page(self) -> Gtk.ScrolledWindow:
            scroll = Gtk.ScrolledWindow()
            scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

            clamp = Adw.Clamp()
            clamp.set_maximum_size(1120)
            clamp.set_tightening_threshold(760)
            scroll.set_child(clamp)

            outer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=18)
            outer.set_margin_top(18)
            outer.set_margin_bottom(24)
            outer.set_margin_start(18)
            outer.set_margin_end(18)
            outer.set_homogeneous(True)
            clamp.set_child(outer)

            # LEFT COLUMN: Hero Next Prayer + Today's 6 Prayer Rows + Offline badge
            left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
            outer.append(left)

            hero = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            hero.add_css_class("ws-hero")
            hero_head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            self._hero_red_dot = Gtk.Box()
            self._hero_red_dot.add_css_class("ws-red-dot")
            self._hero_red_dot.set_valign(Gtk.Align.CENTER)
            self._hero_red_dot.set_visible(False)
            self._hero_sub_lbl = Gtk.Label(xalign=0)
            self._hero_sub_lbl.add_css_class("ws-hero-sub")
            self._hero_sub_lbl.set_hexpand(True)
            self._hero_method_badge = Gtk.Label()
            self._hero_method_badge.add_css_class("ws-badge")
            hero_head.append(self._hero_red_dot)
            hero_head.append(self._hero_sub_lbl)
            hero_head.append(self._hero_method_badge)
            hero.append(hero_head)

            hero_main = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            self._hero_name_lbl = Gtk.Label(xalign=0)
            self._hero_name_lbl.add_css_class("ws-hero-title")
            self._hero_name_lbl.set_hexpand(True)
            self._hero_time_lbl = Gtk.Label(xalign=1)
            self._hero_time_lbl.add_css_class("ws-hero-clock")
            self._hero_time_dots = create_dot_matrix_widget(height_px=30, align="right")
            self._hero_time_dots.set_visible(False)
            hero_main.append(self._hero_name_lbl)
            hero_main.append(self._hero_time_lbl)
            hero_main.append(self._hero_time_dots)
            hero.append(hero_main)

            self._hero_countdown_lbl = Gtk.Label(xalign=0)
            self._hero_countdown_lbl.add_css_class("ws-hero-countdown")
            hero.append(self._hero_countdown_lbl)

            self._hero_progress = Gtk.ProgressBar()
            self._hero_progress.add_css_class("ws-hero-progress")
            hero.append(self._hero_progress)

            self._hero_date_lbl = Gtk.Label(xalign=0)
            self._hero_date_lbl.add_css_class("ws-hero-countdown")
            hero.append(self._hero_date_lbl)
            left.append(hero)

            sched_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            sched_card.add_css_class("ws-card")
            sched_hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            self._today_title_lbl = Gtk.Label(xalign=0)
            self._today_title_lbl.add_css_class("ws-section-title")
            self._today_title_lbl.set_hexpand(True)
            self._offline_lbl = Gtk.Label()
            self._offline_lbl.add_css_class("ws-badge")
            sched_hdr.append(self._today_title_lbl)
            sched_hdr.append(self._offline_lbl)
            sched_card.append(sched_hdr)

            self._prayer_rows: dict[PrayerType, tuple[Gtk.Box, Gtk.Label, Gtk.Label]] = {}
            for ptype in PrayerType:
                row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
                lbl = Gtk.Label(xalign=0)
                lbl.set_hexpand(True)
                t_lbl = Gtk.Label(xalign=1)
                row.append(lbl)
                row.append(t_lbl)
                sched_card.append(row)
                self._prayer_rows[ptype] = (row, lbl, t_lbl)
            left.append(sched_card)

            # Tools & Display card
            tools_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            tools_card.add_css_class("ws-card")
            self._tools_title_lbl = Gtk.Label(xalign=0)
            self._tools_title_lbl.add_css_class("ws-section-title")
            tools_card.append(self._tools_title_lbl)

            tool_btns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            tool_btns.set_homogeneous(True)
            self._btn_tool_qibla = Gtk.Button()
            self._btn_tool_qibla.add_css_class("ws-pill-btn")
            self._btn_tool_qibla.connect("clicked", lambda _b: self.show_qibla())
            self._btn_tool_standby = Gtk.Button()
            self._btn_tool_standby.add_css_class("ws-secondary-btn")
            self._btn_tool_standby.connect("clicked", lambda _b: self.show_standby())
            tool_btns.append(self._btn_tool_qibla)
            tool_btns.append(self._btn_tool_standby)
            tools_card.append(tool_btns)

            red_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            self._night_red_lbl = Gtk.Label(xalign=0)
            self._night_red_lbl.set_hexpand(True)
            self._night_red_lbl.add_css_class("ws-muted")
            self._sw_night_red = Gtk.Switch()
            self._sw_night_red.set_valign(Gtk.Align.CENTER)
            self._sw_night_red.connect("notify::active", self._on_night_red_switch)
            red_row.append(self._night_red_lbl)
            red_row.append(self._sw_night_red)
            tools_card.append(red_row)
            left.append(tools_card)

            # RIGHT COLUMN: Location + 14 Color Themes + Settings & Notifications
            right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
            outer.append(right)

            # Location card
            loc_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            loc_card.add_css_class("ws-card")
            loc_hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            self._loc_title_lbl = Gtk.Label(xalign=0)
            self._loc_title_lbl.add_css_class("ws-section-title")
            self._loc_title_lbl.set_hexpand(True)
            self._loc_current_badge = Gtk.Label()
            self._loc_current_badge.add_css_class("ws-badge")
            loc_hdr.append(self._loc_title_lbl)
            loc_hdr.append(self._loc_current_badge)
            loc_card.append(loc_hdr)

            self._city_dropdown = Gtk.DropDown.new_from_strings([c.city_name for c in OFFLINE_CITIES])
            self._city_dropdown.connect("notify::selected", self._on_city_preset_changed)
            loc_card.append(self._city_dropdown)

            loc_btns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            loc_btns.set_homogeneous(True)
            self._btn_portal_loc = Gtk.Button()
            self._btn_portal_loc.add_css_class("ws-pill-btn")
            self._btn_portal_loc.connect("clicked", self._on_detect_portal_location)
            self._btn_manual_loc = Gtk.Button()
            self._btn_manual_loc.add_css_class("ws-secondary-btn")
            self._btn_manual_loc.connect("clicked", self._on_open_manual_location_dialog)
            loc_btns.append(self._btn_portal_loc)
            loc_btns.append(self._btn_manual_loc)
            loc_card.append(loc_btns)

            auto_method_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            am_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
            am_text.set_hexpand(True)
            self._auto_method_lbl = Gtk.Label(xalign=0)
            self._auto_method_hint = Gtk.Label(xalign=0)
            self._auto_method_hint.add_css_class("ws-muted")
            self._auto_method_hint.set_wrap(True)
            am_text.append(self._auto_method_lbl)
            am_text.append(self._auto_method_hint)
            self._sw_auto_method = Gtk.Switch()
            self._sw_auto_method.set_valign(Gtk.Align.CENTER)
            self._sw_auto_method.connect("notify::active", self._on_auto_method_switch)
            auto_method_row.append(am_text)
            auto_method_row.append(self._sw_auto_method)
            loc_card.append(auto_method_row)
            right.append(loc_card)

            # 14 Color Themes card
            theme_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            theme_card.add_css_class("ws-card")
            th_hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            self._theme_title_lbl = Gtk.Label(xalign=0)
            self._theme_title_lbl.add_css_class("ws-section-title")
            self._theme_title_lbl.set_hexpand(True)
            self._btn_name_style = Gtk.Button()
            self._btn_name_style.add_css_class("ws-secondary-btn")
            self._btn_name_style.connect("clicked", self._on_toggle_name_style)
            th_hdr.append(self._theme_title_lbl)
            th_hdr.append(self._btn_name_style)
            theme_card.append(th_hdr)

            desc_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            self._theme_desc_lbl = Gtk.Label(xalign=0)
            self._theme_desc_lbl.add_css_class("ws-muted")
            self._theme_desc_lbl.set_hexpand(True)
            self._theme_desc_lbl.set_wrap(True)
            self._font_badge_lbl = Gtk.Label()
            self._font_badge_lbl.add_css_class("ws-badge")
            desc_row.append(self._theme_desc_lbl)
            desc_row.append(self._font_badge_lbl)
            theme_card.append(desc_row)

            theme_grid = Gtk.Grid()
            theme_grid.set_row_spacing(6)
            theme_grid.set_column_spacing(6)
            theme_grid.set_column_homogeneous(True)
            self._theme_btns: dict[str, tuple[Gtk.Button, Gtk.Label]] = {}
            for idx, t_def in enumerate(THEMES):
                btn = Gtk.Button()
                btn.connect("clicked", self._on_theme_selected, t_def.key)
                inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                dot = Gtk.Box()
                dot.set_size_request(14, 14)
                dot.set_valign(Gtk.Align.CENTER)
                dot.add_css_class(f"ws-swatch-dot-{t_def.key.lower()}")
                lbl = Gtk.Label(xalign=0)
                lbl.set_ellipsize(3)  # END
                lbl.set_hexpand(True)
                inner.append(dot)
                inner.append(lbl)
                btn.set_child(inner)
                theme_grid.attach(btn, idx % 2, idx // 2, 1, 1)
                self._theme_btns[t_def.key] = (btn, lbl)
            theme_card.append(theme_grid)
            right.append(theme_card)

            # Settings & Notifications card
            set_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            set_card.add_css_class("ws-card")
            self._set_title_lbl = Gtk.Label(xalign=0)
            self._set_title_lbl.add_css_class("ws-section-title")
            set_card.append(self._set_title_lbl)

            self._dd_lang = Gtk.DropDown.new_from_strings(["Bahasa Melayu", "English"])
            self._dd_lang.connect("notify::selected", self._on_lang_changed)
            self._lbl_lang, _ = self._add_labeled_row(set_card, self._dd_lang)

            self._dd_scheme = Gtk.DropDown.new_from_strings(["System", "Light", "Dark"])
            self._dd_scheme.connect("notify::selected", self._on_scheme_changed)
            self._lbl_scheme, _ = self._add_labeled_row(set_card, self._dd_scheme)

            self._dd_method = Gtk.DropDown.new_from_strings([m.display_name_ms for m in CalculationMethod])
            self._dd_method.connect("notify::selected", self._on_method_changed)
            self._lbl_method, _ = self._add_labeled_row(set_card, self._dd_method)

            self._dd_asr = Gtk.DropDown.new_from_strings([a.label_ms for a in AsrMethod])
            self._dd_asr.connect("notify::selected", self._on_asr_changed)
            self._lbl_asr, _ = self._add_labeled_row(set_card, self._dd_asr)

            self._dd_highlat = Gtk.DropDown.new_from_strings([h.label_ms for h in HighLatitudeRule])
            self._dd_highlat.connect("notify::selected", self._on_highlat_changed)
            self._lbl_highlat, _ = self._add_labeled_row(set_card, self._dd_highlat)

            self._dd_fmt = Gtk.DropDown.new_from_strings(["12-Jam", "24-Jam"])
            self._dd_fmt.connect("notify::selected", self._on_fmt_changed)
            self._lbl_fmt, _ = self._add_labeled_row(set_card, self._dd_fmt)

            self._sw_notif = Gtk.Switch()
            self._sw_notif.set_valign(Gtk.Align.CENTER)
            self._sw_notif.connect("notify::active", self._on_notif_switch)
            self._lbl_notif, _ = self._add_labeled_row(set_card, self._sw_notif)

            self._sw_chime = Gtk.Switch()
            self._sw_chime.set_valign(Gtk.Align.CENTER)
            self._sw_chime.connect("notify::active", self._on_chime_switch)
            self._lbl_chime, _ = self._add_labeled_row(set_card, self._sw_chime)

            self._sw_bg = Gtk.Switch()
            self._sw_bg.set_valign(Gtk.Align.CENTER)
            self._sw_bg.connect("notify::active", self._on_bg_switch)
            self._lbl_bg, _ = self._add_labeled_row(set_card, self._sw_bg)

            self._btn_test_beep = Gtk.Button()
            self._btn_test_beep.add_css_class("ws-pill-btn")
            self._btn_test_beep.connect("clicked", lambda _b: on_test_notification())
            set_card.append(self._btn_test_beep)
            right.append(set_card)

            return scroll

        def _add_labeled_row(self, parent: Gtk.Box, control: Gtk.Widget) -> tuple[Gtk.Label, Gtk.Box]:
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            lbl = Gtk.Label(xalign=0)
            lbl.set_hexpand(True)
            lbl.add_css_class("ws-muted")
            row.append(lbl)
            row.append(control)
            parent.append(row)
            return lbl, row

        def _sync_controls_from_config(self) -> None:
            self._updating_ui = True
            lang = self._config.get_language()
            self._dd_lang.set_selected(0 if lang == AppLanguage.MALAY else 1)

            scheme_list = ("system", "light", "dark")
            self._dd_scheme.set_selected(scheme_list.index(self._config.color_scheme))
            self._dd_scheme.set_model(
                Gtk.StringList.new([tr("scheme_system", lang), tr("scheme_light", lang), tr("scheme_dark", lang)])
            )
            self._dd_scheme.set_selected(scheme_list.index(self._config.color_scheme))

            methods = list(CalculationMethod)
            self._dd_method.set_model(Gtk.StringList.new([m.label(lang) for m in methods]))
            self._dd_method.set_selected(methods.index(self._config.get_method()))

            asrs = list(AsrMethod)
            self._dd_asr.set_model(Gtk.StringList.new([a.label(lang) for a in asrs]))
            self._dd_asr.set_selected(asrs.index(self._config.get_asr_method()))

            hls = list(HighLatitudeRule)
            self._dd_highlat.set_model(Gtk.StringList.new([h.label(lang) for h in hls]))
            self._dd_highlat.set_selected(hls.index(self._config.get_high_lat_rule()))

            self._dd_fmt.set_model(Gtk.StringList.new([tr("fmt_12h", lang), tr("fmt_24h", lang)]))
            self._dd_fmt.set_selected(1 if self._config.use_24h else 0)

            self._sw_notif.set_active(self._config.notifications_enabled)
            self._sw_chime.set_active(self._config.play_chime)
            self._sw_bg.set_active(self._config.run_in_background)
            self._sw_auto_method.set_active(self._config.auto_switch_method)
            self._sw_night_red.set_active(self._config.standby_night_red)

            loc = self._config.get_location()
            for idx, preset in enumerate(OFFLINE_CITIES):
                if preset.city_name == loc.city_name:
                    self._city_dropdown.set_selected(idx)
                    break
            self._updating_ui = False

        def refresh_now(self, now_override: Optional[datetime] = None) -> None:
            lang = self._config.get_language()
            loc = self._config.get_location()
            tz = ZoneInfo(loc.timezone_name)
            now = now_override or datetime.now(tz)
            today = now.date()
            method = self._config.get_method()
            asr = self._config.get_asr_method()
            hl = self._config.get_high_lat_rule()

            today_times = calculate_prayer_times(today, loc.latitude, loc.longitude, tz, method, asr, hl)
            tomorrow_times = calculate_prayer_times(today + timedelta(days=1), loc.latitude, loc.longitude, tz, method, asr, hl)
            state = resolve_next_prayer(now, today_times, tomorrow_times)

            if state.current_prayer == PrayerType.ISHA and not state.is_next_prayer_tomorrow and state.next_prayer == PrayerType.FAJR:
                prev_boundary = calculate_prayer_times(today - timedelta(days=1), loc.latitude, loc.longitude, tz, method, asr, hl).isha
            elif state.is_next_prayer_tomorrow:
                prev_boundary = today_times.isha
            elif state.current_prayer is not None:
                prev_boundary = today_times.time_for(state.current_prayer)
            else:
                prev_boundary = today_times.isha - timedelta(days=1)

            is_dark, accent_rgb = get_theme_context()
            theme = self._config.get_theme()
            palette: ThemePalette = resolve_palette(theme, is_dark, accent_rgb)

            # Update chrome & localized strings
            self.set_title(tr("app_title", lang))
            self._nav_btns["schedule"].set_label(tr("tab_schedule", lang))
            self._nav_btns["qibla"].set_label(tr("tab_qibla", lang))
            self._nav_btns["standby"].set_label(tr("tab_standby", lang))
            self._btn_compact.set_tooltip_text(tr("btn_widget_mode", lang))
            self._btn_scheme.set_icon_name(
                "weather-clear-symbolic" if is_dark else "weather-clear-night-symbolic"
            )

            # Hero card
            self._hero_red_dot.set_visible(theme.key == "UMAR_PASHA")
            self._hero_sub_lbl.set_text(tr("next_prayer_header", lang))
            self._hero_method_badge.set_text(method.short_name)
            next_name = state.next_prayer.label(lang)
            if state.is_next_prayer_tomorrow:
                next_name = f"{next_name} ({tr('tomorrow', lang)})"
            self._hero_name_lbl.set_text(next_name)
            time_str = format_prayer_time(state.next_prayer_time, self._config.use_24h, lang)
            if theme.key == "UMAR_PASHA":
                self._hero_time_dots.set_clock(time_str, palette.hero_gold, height_override=30)
                self._hero_time_dots.set_visible(True)
                self._hero_time_lbl.set_visible(False)
            else:
                self._hero_time_lbl.set_text(time_str)
                self._hero_time_lbl.set_visible(True)
                self._hero_time_dots.set_visible(False)
            self._hero_countdown_lbl.set_text(format_countdown(state.time_remaining, lang))
            pct = compute_progress_percent(prev_boundary, state.next_prayer_time, now)
            self._hero_progress.set_fraction(pct / 100.0)
            hijri = format_hijri(today, lang)
            greg = now.strftime("%a, %d %b %Y")
            self._hero_date_lbl.set_text(f"{hijri} • {greg}" if hijri else greg)

            # Today's 6 prayer rows
            self._today_title_lbl.set_text(tr("today_schedule", lang))
            self._offline_lbl.set_text(tr("offline_badge", lang))
            for ptype, (row, lbl, t_lbl) in self._prayer_rows.items():
                is_next = (not state.is_next_prayer_tomorrow) and (state.next_prayer == ptype)
                ptime = today_times.time_for(ptype)
                passed = ptime <= now
                lbl.set_text(ptype.label(lang))
                t_lbl.set_text(format_prayer_time(ptime, self._config.use_24h, lang))
                if is_next:
                    row.set_css_classes(["ws-slot-active"])
                    lbl.set_css_classes(["ws-slot-active-text"])
                    t_lbl.set_css_classes(["ws-slot-active-text"])
                else:
                    row.set_css_classes(["ws-slot"])
                    lbl.set_css_classes(["ws-slot-passed" if passed else "ws-slot-label"])
                    t_lbl.set_css_classes(["ws-slot-passed" if passed else "ws-slot-time"])

            # Location, Themes, Tools & Settings strings
            self._loc_title_lbl.set_text(tr("section_location", lang))
            self._loc_current_badge.set_text(loc.display_label())
            self._btn_portal_loc.set_label(tr("btn_detect_portal", lang))
            self._btn_manual_loc.set_label(tr("btn_manual_location", lang))
            self._auto_method_lbl.set_text(tr("label_auto_method", lang))
            self._auto_method_hint.set_text(tr("label_auto_method_hint", lang))

            self._theme_title_lbl.set_text(tr("section_theme", lang))
            self._btn_name_style.set_label(
                tr("name_style_club" if self._config.use_club_names else "name_style_classic", lang)
            )
            self._theme_desc_lbl.set_text(theme.description(lang))
            self._font_badge_lbl.set_text(theme.font_label)
            for t_def in THEMES:
                btn, lbl = self._theme_btns[t_def.key]
                lbl.set_text(t_def.label(lang, self._config.use_club_names))
                btn.set_css_classes(["ws-swatch-btn-active" if t_def.key == theme.key else "ws-swatch-btn"])

            self._tools_title_lbl.set_text(tr("section_tools", lang))
            self._btn_tool_qibla.set_label(tr("btn_open_qibla", lang))
            self._btn_tool_standby.set_label(tr("btn_open_standby", lang))
            self._night_red_lbl.set_text(tr("label_night_red", lang))

            self._set_title_lbl.set_text(tr("section_settings", lang))
            self._lbl_lang.set_text(tr("label_language", lang))
            self._lbl_scheme.set_text(tr("label_color_scheme", lang))
            self._lbl_method.set_text(tr("label_method", lang))
            self._lbl_asr.set_text(tr("label_asr", lang))
            self._lbl_highlat.set_text(tr("label_high_lat", lang))
            self._lbl_fmt.set_text(tr("label_time_format", lang))
            self._lbl_notif.set_text(tr("label_notifications", lang))
            self._lbl_chime.set_text(tr("label_chime", lang))
            self._lbl_bg.set_text(tr("label_background", lang))
            self._btn_test_beep.set_label(tr("btn_test_beep", lang))

            # Update secondary views
            self._qibla_view.update(loc, lang, palette, is_dark)
            self._standby_view.update(
                now, loc, state, prev_boundary, lang, self._config.use_24h,
                theme, palette, self._config.standby_night_red, self._is_fullscreen,
            )
            self._compact_view.update(
                now, loc, state, prev_boundary, lang, self._config.use_24h, theme, palette,
            )

        def show_toast(self, message: str) -> None:
            toast = Adw.Toast.new(message)
            toast.set_timeout(4)
            self._toast_overlay.add_toast(toast)

        def _apply_mode_chrome(self, page_name: str) -> None:
            self._stack.set_visible_child_name(page_name)
            show_header = page_name in ("schedule", "qibla")
            self._header.set_visible(show_header)
            if page_name != "standby" and self._is_fullscreen:
                self.unfullscreen()
                self._is_fullscreen = False

        def set_compact_mode(self, enabled: bool) -> None:
            self._compact_mode = enabled
            self._config.compact_mode = enabled
            on_config_changed()
            if enabled:
                self._apply_mode_chrome("widget")
                self.set_default_size(*self._compact_size)
                self.set_size_request(380, 250)
            else:
                self.set_size_request(-1, -1)
                self.set_default_size(*self._default_size)
                self._active_page = "schedule"
                self._nav_btns["schedule"].set_active(True)
                self._apply_mode_chrome("schedule")

        def show_schedule(self) -> None:
            self._compact_mode = False
            self._config.compact_mode = False
            self._active_page = "schedule"
            self._nav_btns["schedule"].set_active(True)
            self.set_size_request(-1, -1)
            self._apply_mode_chrome("schedule")
            self.refresh_now()

        def show_qibla(self) -> None:
            self._compact_mode = False
            self._active_page = "qibla"
            self._nav_btns["qibla"].set_active(True)
            self.set_size_request(-1, -1)
            self._apply_mode_chrome("qibla")
            self.refresh_now()

        def show_standby(self, fullscreen: bool = False) -> None:
            self._compact_mode = False
            self._active_page = "standby"
            self._nav_btns["standby"].set_active(True)
            self.set_size_request(-1, -1)
            self._apply_mode_chrome("standby")
            if fullscreen and not self._is_fullscreen:
                self.fullscreen()
                self._is_fullscreen = True
            self.refresh_now()

        def exit_standby_mode(self) -> None:
            if self._is_fullscreen:
                self.unfullscreen()
                self._is_fullscreen = False
            self.show_schedule()

        def _on_nav_toggled(self, btn: Gtk.ToggleButton, key: str) -> None:
            if not btn.get_active() or self._updating_ui:
                return
            self._updating_ui = True
            for other_key, other_btn in self._nav_btns.items():
                if other_key != key:
                    other_btn.set_active(False)
            self._updating_ui = False
            self._active_page = key
            self._compact_mode = False
            self._apply_mode_chrome(key)
            self.refresh_now()

        def _on_cycle_color_scheme(self, _btn) -> None:
            is_dark, _ = get_theme_context()
            self._config.color_scheme = "light" if is_dark else "dark"
            self._sync_controls_from_config()
            on_config_changed()

        def _on_toggle_night_red(self) -> None:
            self._config.standby_night_red = not self._config.standby_night_red
            self._updating_ui = True
            self._sw_night_red.set_active(self._config.standby_night_red)
            self._updating_ui = False
            on_config_changed()

        def _on_night_red_switch(self, sw: Gtk.Switch, _pspec) -> None:
            if self._updating_ui:
                return
            self._config.standby_night_red = sw.get_active()
            on_config_changed()

        def _on_toggle_fullscreen(self) -> None:
            if self._is_fullscreen:
                self.unfullscreen()
                self._is_fullscreen = False
            else:
                self.fullscreen()
                self._is_fullscreen = True
            self.refresh_now()

        def _on_theme_selected(self, _btn, theme_key: str) -> None:
            self._config.theme = theme_key
            on_config_changed()

        def _on_toggle_name_style(self, _btn) -> None:
            self._config.use_club_names = not self._config.use_club_names
            on_config_changed()

        def _on_city_preset_changed(self, dd: Gtk.DropDown, _pspec) -> None:
            if self._updating_ui:
                return
            idx = dd.get_selected()
            if 0 <= idx < len(OFFLINE_CITIES):
                loc = OFFLINE_CITIES[idx]
                self._config.set_location(loc)
                if self._config.auto_switch_method and loc.country_code:
                    self._config.calculation_method = CalculationMethod.default_for_country_code(loc.country_code).name
                    self._sync_controls_from_config()
                on_config_changed()

        def _on_detect_portal_location(self, _btn) -> None:
            lang = self._config.get_language()
            self.show_toast(tr("portal_detecting", lang))

            def on_ok(lat: float, lon: float) -> None:
                tz_name = self._config.timezone_name
                loc = UserLocation(lat, lon, f"{lat:.2f}°, {lon:.2f}°", tz_name, self._config.country_code, False)
                self._config.set_location(loc)
                self.show_toast(tr("portal_updated", lang))
                on_config_changed()

            def on_err(_msg: str) -> None:
                self.show_toast(tr("portal_unavailable", lang))

            GLib.idle_add(lambda: (request_portal_location(on_ok, on_err), False)[1])

        def _on_open_manual_location_dialog(self, _btn) -> None:
            lang = self._config.get_language()
            loc = self._config.get_location()
            dlg = Gtk.Window(transient_for=self, modal=True, title=tr("manual_title", lang))
            dlg.set_default_size(380, -1)
            dlg.add_css_class("ws-window")

            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            box.set_margin_top(16)
            box.set_margin_bottom(16)
            box.set_margin_start(16)
            box.set_margin_end(16)
            dlg.set_child(box)

            e_city = Gtk.Entry(placeholder_text=tr("manual_city", lang))
            e_city.set_text(loc.city_name)
            e_lat = Gtk.Entry(placeholder_text=tr("manual_lat", lang))
            e_lat.set_text(f"{loc.latitude:.4f}")
            e_lon = Gtk.Entry(placeholder_text=tr("manual_lon", lang))
            e_lon.set_text(f"{loc.longitude:.4f}")
            e_tz = Gtk.Entry(placeholder_text=tr("manual_tz", lang))
            e_tz.set_text(loc.timezone_name)
            e_cc = Gtk.Entry(placeholder_text=tr("manual_country", lang))
            e_cc.set_text(loc.country_code)

            for field_key, entry in (
                ("manual_city", e_city),
                ("manual_lat", e_lat),
                ("manual_lon", e_lon),
                ("manual_tz", e_tz),
                ("manual_country", e_cc),
            ):
                lbl = Gtk.Label(label=tr(field_key, lang), xalign=0)
                lbl.add_css_class("ws-muted")
                box.append(lbl)
                box.append(entry)

            err_lbl = Gtk.Label(xalign=0)
            err_lbl.set_wrap(True)
            err_lbl.add_css_class("ws-muted")
            box.append(err_lbl)

            actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            actions.set_halign(Gtk.Align.END)
            btn_cancel = Gtk.Button(label=tr("action_cancel", lang))
            btn_cancel.add_css_class("ws-secondary-btn")
            btn_cancel.connect("clicked", lambda _b: dlg.close())
            btn_save = Gtk.Button(label=tr("action_save", lang))
            btn_save.add_css_class("ws-pill-btn")

            def on_save(_b) -> None:
                try:
                    lat = float(e_lat.get_text().strip())
                    lon = float(e_lon.get_text().strip())
                    tz_text = e_tz.get_text().strip()
                    ZoneInfo(tz_text)
                    if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
                        raise ValueError("range")
                except Exception:
                    err_lbl.set_text(tr("manual_invalid", lang))
                    return
                cc = e_cc.get_text().strip().upper()
                new_loc = UserLocation(lat, lon, e_city.get_text().strip(), tz_text, cc, True)
                self._config.set_location(new_loc)
                if self._config.auto_switch_method and cc:
                    self._config.calculation_method = CalculationMethod.default_for_country_code(cc).name
                    self._sync_controls_from_config()
                dlg.close()
                on_config_changed()

            btn_save.connect("clicked", on_save)
            actions.append(btn_cancel)
            actions.append(btn_save)
            box.append(actions)
            dlg.present()

        def _on_auto_method_switch(self, sw: Gtk.Switch, _pspec) -> None:
            if self._updating_ui:
                return
            self._config.auto_switch_method = sw.get_active()
            on_config_changed()

        def _on_lang_changed(self, dd: Gtk.DropDown, _pspec) -> None:
            if self._updating_ui:
                return
            self._config.language = "ms" if dd.get_selected() == 0 else "en"
            self._sync_controls_from_config()
            on_config_changed()

        def _on_scheme_changed(self, dd: Gtk.DropDown, _pspec) -> None:
            if self._updating_ui:
                return
            self._config.color_scheme = ("system", "light", "dark")[dd.get_selected()]
            on_config_changed()

        def _on_method_changed(self, dd: Gtk.DropDown, _pspec) -> None:
            if self._updating_ui:
                return
            methods = list(CalculationMethod)
            idx = dd.get_selected()
            if 0 <= idx < len(methods):
                self._config.calculation_method = methods[idx].name
                on_config_changed()

        def _on_asr_changed(self, dd: Gtk.DropDown, _pspec) -> None:
            if self._updating_ui:
                return
            asrs = list(AsrMethod)
            idx = dd.get_selected()
            if 0 <= idx < len(asrs):
                self._config.asr_method = asrs[idx].name
                on_config_changed()

        def _on_highlat_changed(self, dd: Gtk.DropDown, _pspec) -> None:
            if self._updating_ui:
                return
            hls = list(HighLatitudeRule)
            idx = dd.get_selected()
            if 0 <= idx < len(hls):
                self._config.high_lat_rule = hls[idx].name
                on_config_changed()

        def _on_fmt_changed(self, dd: Gtk.DropDown, _pspec) -> None:
            if self._updating_ui:
                return
            self._config.time_format = "24h" if dd.get_selected() == 1 else "12h"
            on_config_changed()

        def _on_notif_switch(self, sw: Gtk.Switch, _pspec) -> None:
            if self._updating_ui:
                return
            self._config.notifications_enabled = sw.get_active()
            on_config_changed()

        def _on_chime_switch(self, sw: Gtk.Switch, _pspec) -> None:
            if self._updating_ui:
                return
            self._config.play_chime = sw.get_active()
            on_config_changed()

        def _on_bg_switch(self, sw: Gtk.Switch, _pspec) -> None:
            if self._updating_ui:
                return
            enabled = sw.get_active()
            self._config.run_in_background = enabled
            on_config_changed()
            request_background_portal(
                autostart=enabled,
                reason="Keep sending native offline prayer time reminders",
            )

        def _on_close_request(self, _win) -> bool:
            if self._config.run_in_background and not self._compact_mode:
                self.set_visible(False)
                return True
            app.quit()
            return False

    return MainWindow()
