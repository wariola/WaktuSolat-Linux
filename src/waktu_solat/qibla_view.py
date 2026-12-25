"""Native GTK4/Cairo Qibla compass view matching Android `QiblaCompassView.kt`."""

from __future__ import annotations

import math

from .dot_matrix import hex_to_rgba
from .i18n import tr
from .models import AppLanguage, UserLocation
from .qibla import (
    calculate_bearing,
    calculate_distance_km,
    cardinal_direction,
    is_aligned,
    normalize_degrees,
    relative_angle,
)
from .themes import ThemePalette


def draw_qibla_dial_cairo(
    cr,
    width: float,
    height: float,
    qibla_bearing: float,
    heading_deg: float,
    aligned: bool,
    palette: ThemePalette,
    is_dark: bool,
    cardinals: tuple[str, str, str, str],
) -> None:
    cx = width / 2.0
    cy = height / 2.0
    radius = (min(width, height) / 2.0) - 22.0
    if radius <= 10.0:
        return

    aligned_hex = "#24B45E" if is_dark else "#00873E"
    sr, sg, sb, sa = hex_to_rgba(palette.item_bg)
    rr, rg, rb, ra = hex_to_rgba(palette.border)
    pr, pg, pb, pa = hex_to_rgba(palette.text_primary)
    secr, secg, secb, seca = hex_to_rgba(palette.text_secondary)
    ar, ag, ab, aa = hex_to_rgba(palette.pill_bg)
    alr, alg, alb, ala = hex_to_rgba(aligned_hex)

    # Outer disc
    cr.set_source_rgba(sr, sg, sb, sa)
    cr.arc(cx, cy, radius, 0.0, 2.0 * math.pi)
    cr.fill()

    # Outer ring (thick green highlight when aligned within ±5°)
    if aligned:
        cr.set_source_rgba(alr, alg, alb, ala)
        cr.set_line_width(4.0)
    else:
        cr.set_source_rgba(rr, rg, rb, ra)
        cr.set_line_width(2.0)
    cr.arc(cx, cy, radius, 0.0, 2.0 * math.pi)
    cr.stroke()

    # Subtle inner guide ring
    cr.set_source_rgba(rr, rg, rb, ra * 0.85)
    cr.set_line_width(1.0)
    cr.arc(cx, cy, radius * 0.72, 0.0, 2.0 * math.pi)
    cr.stroke()

    # Fixed heading triangle notch at 12 o'clock
    if aligned:
        cr.set_source_rgba(alr, alg, alb, ala)
    else:
        cr.set_source_rgba(pr, pg, pb, pa)
    cr.new_path()
    cr.move_to(cx, cy - radius - 14.0)
    cr.line_to(cx - 6.5, cy - radius - 3.0)
    cr.line_to(cx + 6.5, cy - radius - 3.0)
    cr.close_path()
    cr.fill()

    # Rotating compass dial
    cr.save()
    cr.translate(cx, cy)
    cr.rotate(-math.radians(heading_deg))

    for i in range(72):
        angle_deg = i * 5.0
        is_major = (angle_deg % 90.0) == 0.0
        is_mid = (angle_deg % 30.0) == 0.0
        tick_len = 12.0 if is_major else (8.0 if is_mid else 4.0)
        if i == 0:
            cr.set_source_rgba(alr, alg, alb, 0.95)
        elif is_major:
            cr.set_source_rgba(pr, pg, pb, 0.92)
        else:
            cr.set_source_rgba(secr, secg, secb, 0.90 if is_mid else 0.42)
        cr.set_line_width(2.4 if is_major else 1.2)
        cr.set_line_cap(1)  # ROUND
        rad = math.radians(angle_deg - 90.0)
        outer_r = radius - 6.0
        inner_r = outer_r - tick_len
        cr.move_to(math.cos(rad) * outer_r, math.sin(rad) * outer_r)
        cr.line_to(math.cos(rad) * inner_r, math.sin(rad) * inner_r)
        cr.stroke()

    # Cardinal labels
    cr.select_font_face("Sans", 0, 1)  # NORMAL, BOLD
    cr.set_font_size(14.0)
    label_r = radius - 28.0
    for idx, label in enumerate(cardinals):
        rad = math.radians(idx * 90.0 - 90.0)
        lx = math.cos(rad) * label_r
        ly = math.sin(rad) * label_r
        ext = cr.text_extents(label)
        if idx == 0:
            cr.set_source_rgba(ar, ag, ab, aa)
        else:
            cr.set_source_rgba(secr, secg, secb, seca)
        cr.move_to(lx - ext.width / 2.0 - ext.x_bearing, ly - ext.height / 2.0 - ext.y_bearing)
        cr.show_text(label)

    # Qibla needle rotated to Kaaba azimuth
    cr.rotate(math.radians(qibla_bearing))
    if aligned:
        cr.set_source_rgba(alr, alg, alb, ala)
    else:
        cr.set_source_rgba(ar, ag, ab, aa)
    cr.new_path()
    cr.move_to(0.0, -radius + 16.0)
    cr.line_to(-10.0, 8.0)
    cr.line_to(0.0, -2.0)
    cr.line_to(10.0, 8.0)
    cr.close_path()
    cr.fill()

    # Kaaba marker square near needle tip
    sq = 5.5
    sq_y = -radius + 42.0
    cr.rectangle(-sq, sq_y - sq, sq * 2.0, sq * 2.0)
    cr.fill()

    cr.restore()

    # Center pivot cap
    if aligned:
        cr.set_source_rgba(alr, alg, alb, ala)
    else:
        cr.set_source_rgba(ar, ag, ab, aa)
    cr.arc(cx, cy, 8.0, 0.0, 2.0 * math.pi)
    cr.fill()
    cr.set_source_rgba(sr, sg, sb, sa)
    cr.arc(cx, cy, 3.2, 0.0, 2.0 * math.pi)
    cr.fill()


def create_qibla_view():
    """Creates a GTK4 Qibla compass view widget."""
    import gi

    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk

    class QiblaView(Gtk.Box):
        def __init__(self) -> None:
            super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            self.set_margin_top(16)
            self.set_margin_bottom(16)
            self.set_margin_start(16)
            self.set_margin_end(16)
            self.set_halign(Gtk.Align.CENTER)
            self.set_valign(Gtk.Align.CENTER)

            self._bearing = 292.5
            self._heading = 0.0
            self._distance_km = 6974
            self._lang = AppLanguage.MALAY
            self._is_dark = True
            self._palette: ThemePalette | None = None
            self._updating = False

            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            card.add_css_class("ws-card")
            card.set_size_request(380, -1)
            self.append(card)

            header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            titles = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            titles.set_hexpand(True)
            self._title_lbl = Gtk.Label(xalign=0)
            self._title_lbl.add_css_class("ws-section-title")
            self._subtitle_lbl = Gtk.Label(xalign=0)
            self._subtitle_lbl.add_css_class("ws-muted")
            titles.append(self._title_lbl)
            titles.append(self._subtitle_lbl)
            header.append(titles)
            card.append(header)

            self._dial = Gtk.DrawingArea()
            self._dial.set_content_width(270)
            self._dial.set_content_height(270)
            self._dial.set_halign(Gtk.Align.CENTER)
            self._dial.set_draw_func(self._on_draw_dial)
            card.append(self._dial)

            self._status_lbl = Gtk.Label()
            self._status_lbl.set_halign(Gtk.Align.CENTER)
            self._status_lbl.add_css_class("ws-qibla-pending")
            card.append(self._status_lbl)

            readouts = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            readouts.set_homogeneous(True)

            b_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            b_box.add_css_class("ws-slot")
            self._bearing_title = Gtk.Label()
            self._bearing_title.add_css_class("ws-muted")
            self._bearing_val = Gtk.Label()
            self._bearing_val.add_css_class("ws-slot-time")
            b_box.append(self._bearing_title)
            b_box.append(self._bearing_val)

            h_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            h_box.add_css_class("ws-slot")
            self._heading_title = Gtk.Label()
            self._heading_title.add_css_class("ws-muted")
            self._heading_val = Gtk.Label()
            self._heading_val.add_css_class("ws-slot-time")
            h_box.append(self._heading_title)
            h_box.append(self._heading_val)

            readouts.append(b_box)
            readouts.append(h_box)
            card.append(readouts)

            ctrl_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            ctrl_box.add_css_class("ws-slot")
            top_ctrl = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            self._slider_lbl = Gtk.Label(xalign=0)
            self._slider_lbl.set_hexpand(True)
            self._slider_lbl.add_css_class("ws-muted")
            self._snap_btn = Gtk.Button()
            self._snap_btn.add_css_class("ws-pill-btn")
            self._snap_btn.connect("clicked", self._on_snap)
            top_ctrl.append(self._slider_lbl)
            top_ctrl.append(self._snap_btn)
            ctrl_box.append(top_ctrl)

            adj = Gtk.Adjustment(value=0.0, lower=0.0, upper=359.0, step_increment=1.0, page_increment=10.0)
            self._scale = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL, adjustment=adj)
            self._scale.set_digits(0)
            self._scale.set_draw_value(False)
            self._scale.connect("value-changed", self._on_heading_changed)
            ctrl_box.append(self._scale)
            card.append(ctrl_box)

            self._note_lbl = Gtk.Label()
            self._note_lbl.set_wrap(True)
            self._note_lbl.set_max_width_chars(44)
            self._note_lbl.set_justify(Gtk.Justification.CENTER)
            self._note_lbl.add_css_class("ws-muted")
            card.append(self._note_lbl)

        def update(
            self,
            location: UserLocation,
            language: AppLanguage,
            palette: ThemePalette,
            is_dark: bool,
        ) -> None:
            self._lang = language
            self._palette = palette
            self._is_dark = is_dark
            self._bearing = calculate_bearing(location.latitude, location.longitude)
            self._distance_km = int(round(calculate_distance_km(location.latitude, location.longitude)))

            self._title_lbl.set_text(tr("qibla_title", language))
            dist_txt = tr("qibla_distance_fmt", language, km=self._distance_km)
            self._subtitle_lbl.set_text(f"{location.display_label()} • {dist_txt}")
            self._bearing_title.set_text(tr("qibla_bearing", language))
            self._heading_title.set_text(tr("qibla_heading", language))
            self._slider_lbl.set_text(tr("qibla_slider_label", language))
            self._snap_btn.set_label(tr("qibla_snap", language))
            self._note_lbl.set_text(tr("qibla_desktop_note", language))
            self._refresh_readouts()

        def _refresh_readouts(self) -> None:
            card_dir = cardinal_direction(self._bearing, self._lang)
            self._bearing_val.set_text(f"{self._bearing:.1f}° {card_dir}")
            self._heading_val.set_text(f"{int(round(self._heading))}°")

            aligned = is_aligned(self._bearing, self._heading, 5.0)
            rel = relative_angle(self._bearing, self._heading)
            if aligned:
                self._status_lbl.set_text(tr("qibla_facing", self._lang))
                self._status_lbl.remove_css_class("ws-qibla-pending")
                self._status_lbl.add_css_class("ws-qibla-aligned")
            else:
                key = "qibla_turn_right" if rel > 0 else "qibla_turn_left"
                self._status_lbl.set_text(tr(key, self._lang, deg=int(round(abs(rel)))))
                self._status_lbl.remove_css_class("ws-qibla-aligned")
                self._status_lbl.add_css_class("ws-qibla-pending")
            self._dial.queue_draw()

        def _on_heading_changed(self, scale) -> None:
            if self._updating:
                return
            self._heading = normalize_degrees(scale.get_value())
            self._refresh_readouts()

        def _on_snap(self, _btn) -> None:
            self._updating = True
            self._heading = normalize_degrees(round(self._bearing) % 360)
            self._scale.set_value(self._heading)
            self._updating = False
            self._refresh_readouts()

        def _on_draw_dial(self, _area, cr, width: int, height: int) -> None:
            if self._palette is None:
                return
            cardinals = ("U", "T", "S", "B") if self._lang == AppLanguage.MALAY else ("N", "E", "S", "W")
            aligned = is_aligned(self._bearing, self._heading, 5.0)
            draw_qibla_dial_cairo(
                cr,
                float(width),
                float(height),
                self._bearing,
                self._heading,
                aligned,
                self._palette,
                self._is_dark,
                cardinals,
            )

    return QiblaView()
