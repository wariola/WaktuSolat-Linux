"""StandBy Desk Clock view matching Android `StandByClockController.kt` (Night Red + OLED shift)."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Callable

from .calculator import PrayerScheduleState, compute_progress_percent, format_countdown, format_prayer_time
from .dot_matrix import create_dot_matrix_widget
from .hijri import format_hijri
from .i18n import tr
from .models import AppLanguage, PrayerType, UserLocation
from .themes import ThemeDefinition, ThemePalette


def compute_burn_in_offset_dp(minute_tick: int) -> tuple[float, float]:
    """Deterministic OLED burn-in protection shift bounded strictly within [-8.0, +8.0]."""
    angle = (minute_tick % 12) * (math.pi / 6.0)
    x = max(-8.0, min(8.0, math.cos(angle) * 6.0))
    y = max(-8.0, min(8.0, math.sin(angle * 2.0) * 5.0))
    return (round(x, 2), round(y, 2))


def create_standby_view(
    on_toggle_night_red: Callable[[], None],
    on_toggle_fullscreen: Callable[[], None],
    on_close: Callable[[], None],
):
    """Creates a GTK4 StandBy Desk Clock view widget."""
    import gi

    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk

    class StandByView(Gtk.Box):
        def __init__(self) -> None:
            super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=16)
            self.set_hexpand(True)
            self.set_vexpand(True)
            self.add_css_class("ws-standby-root")
            self.set_margin_top(0)
            self.set_margin_bottom(0)
            self.set_margin_start(0)
            self.set_margin_end(0)

            inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
            inner.set_margin_top(20)
            inner.set_margin_bottom(24)
            inner.set_margin_start(24)
            inner.set_margin_end(24)
            inner.set_hexpand(True)
            inner.set_vexpand(True)
            self.append(inner)

            # Top action bar
            top_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            self._btn_red = Gtk.Button()
            self._btn_red.connect("clicked", lambda _b: on_toggle_night_red())
            self._btn_full = Gtk.Button()
            self._btn_full.connect("clicked", lambda _b: on_toggle_fullscreen())
            spacer = Gtk.Box()
            spacer.set_hexpand(True)
            self._shift_lbl = Gtk.Label()
            self._btn_close = Gtk.Button()
            self._btn_close.connect("clicked", lambda _b: on_close())

            top_bar.append(self._btn_red)
            top_bar.append(self._btn_full)
            top_bar.append(spacer)
            top_bar.append(self._shift_lbl)
            top_bar.append(self._btn_close)
            inner.append(top_bar)

            # Shiftable content container (for per-minute OLED burn-in shift)
            self._shift_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=28)
            self._shift_box.set_hexpand(True)
            self._shift_box.set_vexpand(True)
            self._shift_box.set_valign(Gtk.Align.CENTER)
            self._shift_box.set_halign(Gtk.Align.CENTER)
            inner.append(self._shift_box)

            # Left pane: city, giant live clock, Hijri + Gregorian date
            left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            left.set_valign(Gtk.Align.CENTER)
            left.set_halign(Gtk.Align.CENTER)
            self._city_lbl = Gtk.Label()
            self._clock_lbl = Gtk.Label()
            self._clock_dots = create_dot_matrix_widget(height_px=56, align="center")
            self._clock_dots.set_visible(False)
            self._date_lbl = Gtk.Label()
            self._font_lbl = Gtk.Label()
            left.append(self._city_lbl)
            left.append(self._clock_lbl)
            left.append(self._clock_dots)
            left.append(self._date_lbl)
            left.append(self._font_lbl)
            self._shift_box.append(left)

            # Right pane: Next prayer hero card + 6-prayer 3x2 grid
            right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            right.set_valign(Gtk.Align.CENTER)
            right.set_size_request(340, -1)
            self._shift_box.append(right)

            self._hero_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            self._next_header_lbl = Gtk.Label(xalign=0)
            hero_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            self._next_name_lbl = Gtk.Label(xalign=0)
            self._next_name_lbl.set_hexpand(True)
            self._next_time_lbl = Gtk.Label(xalign=1)
            hero_row.append(self._next_name_lbl)
            hero_row.append(self._next_time_lbl)
            self._countdown_lbl = Gtk.Label(xalign=0)
            self._progress = Gtk.ProgressBar()
            self._hero_box.append(self._next_header_lbl)
            self._hero_box.append(hero_row)
            self._hero_box.append(self._countdown_lbl)
            self._hero_box.append(self._progress)
            right.append(self._hero_box)

            self._grid = Gtk.Grid()
            self._grid.set_row_spacing(8)
            self._grid.set_column_spacing(8)
            self._grid.set_column_homogeneous(True)
            self._slot_widgets: dict[PrayerType, tuple[Gtk.Box, Gtk.Label, Gtk.Label]] = {}
            for idx, ptype in enumerate(PrayerType):
                box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
                lbl = Gtk.Label()
                t_lbl = Gtk.Label()
                box.append(lbl)
                box.append(t_lbl)
                self._grid.attach(box, idx % 3, idx // 3, 1, 1)
                self._slot_widgets[ptype] = (box, lbl, t_lbl)
            right.append(self._grid)

        def update(
            self,
            now: datetime,
            location: UserLocation,
            state: PrayerScheduleState,
            previous_boundary: datetime,
            language: AppLanguage,
            use_24h: bool,
            theme: ThemeDefinition,
            palette: ThemePalette,
            night_red: bool,
            is_fullscreen: bool,
        ) -> None:
            # Apply root/mode classes
            self.set_css_classes(["ws-standby-red" if night_red else "ws-standby-root"])
            self._hero_box.set_css_classes(["ws-standby-red-box" if night_red else "ws-standby-box"])
            self._clock_lbl.set_css_classes(["ws-standby-red-clock" if night_red else "ws-standby-clock"])
            self._next_time_lbl.set_css_classes(["ws-standby-red-gold" if night_red else "ws-standby-gold"])
            muted_cls = "ws-standby-red-muted" if night_red else "ws-standby-muted"
            for widget in (self._city_lbl, self._date_lbl, self._font_lbl, self._next_header_lbl, self._countdown_lbl, self._shift_lbl):
                widget.set_css_classes([muted_cls])
            self._progress.set_css_classes(["ws-standby-red-progress" if night_red else "ws-standby-progress"])

            self._btn_red.set_label(tr("night_red_on" if night_red else "night_red_off", language))
            self._btn_red.set_css_classes(["ws-standby-red-slot-active" if night_red else "ws-standby-slot"])
            self._btn_full.set_label(tr("standby_exit_fullscreen" if is_fullscreen else "standby_fullscreen", language))
            self._btn_full.set_css_classes(["ws-standby-red-slot" if night_red else "ws-standby-slot"])
            self._btn_close.set_label(tr("standby_close", language))
            self._btn_close.set_css_classes(["ws-standby-red-slot" if night_red else "ws-standby-slot"])

            # Burn-in shift bounded in [-8, +8]
            minute_tick = int(now.timestamp() // 60)
            dx, dy = compute_burn_in_offset_dp(minute_tick)
            self._shift_box.set_margin_start(max(0, int(round(8 + dx))))
            self._shift_box.set_margin_end(max(0, int(round(8 - dx))))
            self._shift_box.set_margin_top(max(0, int(round(8 + dy))))
            self._shift_box.set_margin_bottom(max(0, int(round(8 - dy))))
            self._shift_lbl.set_text(f"{tr('standby_burn_in', language)} ({dx:+.1f}, {dy:+.1f})px")

            clock_str = format_prayer_time(now, use_24h, language)
            self._city_lbl.set_text(location.display_label().upper())
            if theme.key == "UMAR_PASHA":
                dot_color = "#E03A2E" if night_red else "#FFFFFF"
                self._clock_dots.set_clock(clock_str, dot_color, height_override=56)
                self._clock_dots.set_visible(True)
                self._clock_lbl.set_visible(False)
            else:
                self._clock_lbl.set_text(clock_str)
                self._clock_lbl.set_visible(True)
                self._clock_dots.set_visible(False)

            hijri_str = format_hijri(now.date(), language)
            greg_str = now.strftime("%a, %d %b %Y")
            self._date_lbl.set_text(f"{hijri_str} • {greg_str}" if hijri_str else greg_str)
            self._font_lbl.set_text(theme.font_label)

            self._next_header_lbl.set_text(tr("next_prayer_header", language))
            next_label = state.next_prayer.label(language)
            if state.is_next_prayer_tomorrow:
                next_label = f"{next_label} ({tr('tomorrow', language)})"
            self._next_name_lbl.set_text(next_label)
            self._next_time_lbl.set_text(format_prayer_time(state.next_prayer_time, use_24h, language))
            self._countdown_lbl.set_text(format_countdown(state.time_remaining, language))
            pct = compute_progress_percent(previous_boundary, state.next_prayer_time, now)
            self._progress.set_fraction(pct / 100.0)

            for ptype, (box, lbl, t_lbl) in self._slot_widgets.items():
                is_next = (not state.is_next_prayer_tomorrow) and (state.next_prayer == ptype)
                ptime = state.today_times.time_for(ptype)
                passed = ptime <= now
                lbl.set_text(ptype.label(language, short=True))
                t_lbl.set_text(format_prayer_time(ptime, use_24h, language))
                if is_next:
                    box.set_css_classes(["ws-standby-red-slot-active" if night_red else "ws-standby-slot-active"])
                    txt_cls = "ws-standby-red-active-text" if night_red else "ws-slot-active-text"
                    lbl.set_css_classes([txt_cls])
                    t_lbl.set_css_classes([txt_cls])
                    box.set_opacity(1.0)
                else:
                    box.set_css_classes(["ws-standby-red-slot" if night_red else "ws-standby-slot"])
                    lbl.set_css_classes([muted_cls])
                    t_lbl.set_css_classes([])
                    box.set_opacity(0.48 if passed else 1.0)

    return StandByView()
