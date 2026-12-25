"""Compact desktop widget mode view matching the Android home-screen widget strip."""

from __future__ import annotations

from datetime import datetime
from typing import Callable

from .calculator import PrayerScheduleState, compute_progress_percent, format_countdown, format_prayer_time
from .dot_matrix import create_dot_matrix_widget
from .hijri import format_hijri
from .i18n import tr
from .models import AppLanguage, PrayerType, UserLocation
from .themes import ThemeDefinition, ThemePalette


def create_compact_widget_view(
    on_refresh: Callable[[], None],
    on_expand: Callable[[], None],
):
    """Creates a compact draggable desktop widget view (~420x270)."""
    import gi

    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk

    class CompactWidgetView(Gtk.Box):
        def __init__(self) -> None:
            super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
            self.add_css_class("ws-compact-root")
            self.set_hexpand(True)
            self.set_vexpand(True)

            # Allow dragging compact widget window by grabbing the top area
            handle = Gtk.WindowHandle()
            self.append(handle)

            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            card.add_css_class("ws-compact-card")
            card.set_margin_top(10)
            card.set_margin_bottom(10)
            card.set_margin_start(10)
            card.set_margin_end(10)
            handle.set_child(card)

            # Top row: pin + city + date + refresh + expand
            top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            pin = Gtk.Image.new_from_icon_name("mark-location-symbolic")
            self._loc_lbl = Gtk.Label(xalign=0)
            self._loc_lbl.set_hexpand(True)
            self._loc_lbl.add_css_class("ws-section-title")
            self._date_lbl = Gtk.Label(xalign=1)
            self._date_lbl.add_css_class("ws-muted")

            btn_refresh = Gtk.Button.new_from_icon_name("view-refresh-symbolic")
            btn_refresh.add_css_class("ws-secondary-btn")
            btn_refresh.set_tooltip_text("Refresh")
            btn_refresh.connect("clicked", lambda _b: on_refresh())

            self._btn_expand = Gtk.Button.new_from_icon_name("view-fullscreen-symbolic")
            self._btn_expand.add_css_class("ws-secondary-btn")
            self._btn_expand.connect("clicked", lambda _b: on_expand())

            top.append(pin)
            top.append(self._loc_lbl)
            top.append(self._date_lbl)
            top.append(btn_refresh)
            top.append(self._btn_expand)
            card.append(top)

            # Hero next prayer banner
            hero = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            hero.add_css_class("ws-hero")
            hero_top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            left_h = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            left_h.set_hexpand(True)
            header_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            self._red_dot = Gtk.Box()
            self._red_dot.add_css_class("ws-red-dot")
            self._red_dot.set_valign(Gtk.Align.CENTER)
            self._red_dot.set_visible(False)
            self._next_header = Gtk.Label(xalign=0)
            self._next_header.add_css_class("ws-hero-sub")
            header_row.append(self._red_dot)
            header_row.append(self._next_header)
            self._next_name = Gtk.Label(xalign=0)
            self._next_name.add_css_class("ws-hero-title")
            left_h.append(header_row)
            left_h.append(self._next_name)

            right_h = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            right_h.set_halign(Gtk.Align.END)
            right_h.set_valign(Gtk.Align.CENTER)
            self._next_time = Gtk.Label(xalign=1)
            self._next_time.add_css_class("ws-hero-clock")
            self._next_dots = create_dot_matrix_widget(height_px=24, align="right")
            self._next_dots.set_visible(False)
            self._countdown = Gtk.Label(xalign=1)
            self._countdown.add_css_class("ws-hero-countdown")
            right_h.append(self._next_time)
            right_h.append(self._next_dots)
            right_h.append(self._countdown)

            hero_top.append(left_h)
            hero_top.append(right_h)
            hero.append(hero_top)

            self._progress = Gtk.ProgressBar()
            self._progress.add_css_class("ws-hero-progress")
            hero.append(self._progress)
            card.append(hero)

            # 6-prayer 3x2 grid
            grid = Gtk.Grid()
            grid.set_row_spacing(6)
            grid.set_column_spacing(6)
            grid.set_column_homogeneous(True)
            self._slots: dict[PrayerType, tuple[Gtk.Box, Gtk.Label, Gtk.Label]] = {}
            for idx, ptype in enumerate(PrayerType):
                box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
                lbl = Gtk.Label()
                t_lbl = Gtk.Label()
                box.append(lbl)
                box.append(t_lbl)
                grid.attach(box, idx % 3, idx // 3, 1, 1)
                self._slots[ptype] = (box, lbl, t_lbl)
            card.append(grid)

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
        ) -> None:
            self._loc_lbl.set_text(location.display_label())
            self._date_lbl.set_text(format_hijri(now.date(), language))
            self._btn_expand.set_tooltip_text(tr("btn_full_app", language))
            self._red_dot.set_visible(theme.key == "UMAR_PASHA")
            self._next_header.set_text(tr("next_prayer_header", language))

            next_label = state.next_prayer.label(language)
            if state.is_next_prayer_tomorrow:
                next_label = f"{next_label} ({tr('tomorrow', language)})"
            self._next_name.set_text(next_label)

            time_text = format_prayer_time(state.next_prayer_time, use_24h, language)
            if theme.key == "UMAR_PASHA":
                self._next_dots.set_clock(time_text, palette.hero_gold, height_override=24)
                self._next_dots.set_visible(True)
                self._next_time.set_visible(False)
            else:
                self._next_time.set_text(time_text)
                self._next_time.set_visible(True)
                self._next_dots.set_visible(False)

            self._countdown.set_text(format_countdown(state.time_remaining, language))
            pct = compute_progress_percent(previous_boundary, state.next_prayer_time, now)
            self._progress.set_fraction(pct / 100.0)

            for ptype, (box, lbl, t_lbl) in self._slots.items():
                is_next = (not state.is_next_prayer_tomorrow) and (state.next_prayer == ptype)
                ptime = state.today_times.time_for(ptype)
                passed = ptime <= now
                lbl.set_text(ptype.label(language, short=True))
                t_lbl.set_text(format_prayer_time(ptime, use_24h, language))
                if is_next:
                    box.set_css_classes(["ws-slot-active"])
                    lbl.set_css_classes(["ws-slot-active-text"])
                    t_lbl.set_css_classes(["ws-slot-active-text"])
                else:
                    box.set_css_classes(["ws-slot"])
                    lbl.set_css_classes(["ws-slot-passed" if passed else "ws-slot-label"])
                    t_lbl.set_css_classes(["ws-slot-passed" if passed else "ws-slot-time"])

    return CompactWidgetView()
