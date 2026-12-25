"""Prayer notification due-slot detection and XDG Desktop Portal helpers (Location & Background)."""

from __future__ import annotations

import random
from datetime import date, datetime, timedelta
from typing import Callable, Optional

from .models import PrayerType

ALERT_WINDOW_MINUTES = 15


def build_dedupe_key(target_date: date, prayer_type: PrayerType) -> str:
    return f"{target_date.isoformat()}:{prayer_type.name}"


def find_due_obligatory_prayer(
    now: datetime,
    schedule: list[tuple[PrayerType, datetime]],
    window_minutes: int = ALERT_WINDOW_MINUTES,
) -> Optional[tuple[PrayerType, datetime]]:
    """Returns the most recent obligatory prayer entered within `window_minutes` (skips Sunrise)."""
    window = timedelta(minutes=window_minutes)
    due: Optional[tuple[PrayerType, datetime]] = None
    for ptype, ptime in schedule:
        if not ptype.is_obligatory:
            continue
        delta = now - ptime
        if timedelta(0) <= delta <= window:
            due = (ptype, ptime)
    return due


def _portal_token(prefix: str) -> str:
    return f"ws_{prefix}_{random.randint(100000, 999999)}"


def request_portal_location(
    on_success: Callable[[float, float], None],
    on_error: Callable[[str], None],
) -> None:
    """Asynchronously requests a one-shot location fix via `org.freedesktop.portal.Location`."""
    try:
        from gi.repository import Gio, GLib
    except Exception as exc:
        on_error(str(exc))
        return

    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    except Exception as exc:
        on_error(str(exc))
        return

    sub_id_holder: list[int] = []
    timeout_id_holder: list[int] = []
    finished = [False]

    def cleanup() -> None:
        if sub_id_holder:
            try:
                bus.signal_unsubscribe(sub_id_holder.pop())
            except Exception:
                pass
        if timeout_id_holder:
            try:
                GLib.source_remove(timeout_id_holder.pop())
            except Exception:
                pass

    def fail(msg: str) -> None:
        if finished[0]:
            return
        finished[0] = True
        cleanup()
        on_error(msg)

    def succeed(lat: float, lon: float) -> None:
        if finished[0]:
            return
        finished[0] = True
        cleanup()
        on_success(lat, lon)

    def on_timeout() -> bool:
        timeout_id_holder.clear()
        fail("Location portal timed out")
        return False

    try:
        proxy = Gio.DBusProxy.new_sync(
            bus,
            Gio.DBusProxyFlags.NONE,
            None,
            "org.freedesktop.portal.Desktop",
            "/org/freedesktop/portal/desktop",
            "org.freedesktop.portal.Location",
            None,
        )
        session_token = _portal_token("loc")
        opts = {
            "session_handle_token": GLib.Variant("s", session_token),
            "distance-threshold": GLib.Variant("u", 5000),
            "accuracy": GLib.Variant("u", 3),  # CITY accuracy
        }
        res = proxy.call_sync(
            "CreateSession",
            GLib.Variant("(a{sv})", (opts,)),
            Gio.DBusCallFlags.NONE,
            5000,
            None,
        )
        session_path = res.unpack()[0]

        def on_location_updated(_conn, _sender, _obj, _iface, _signal, params) -> None:
            handle, loc_data = params.unpack()
            if handle != session_path:
                return
            lat = loc_data.get("Latitude")
            lon = loc_data.get("Longitude")
            if lat is not None and lon is not None:
                succeed(float(lat), float(lon))

        sub_id = bus.signal_subscribe(
            "org.freedesktop.portal.Desktop",
            "org.freedesktop.portal.Location",
            "LocationUpdated",
            "/org/freedesktop/portal/desktop",
            None,
            Gio.DBusSignalFlags.NONE,
            on_location_updated,
        )
        sub_id_holder.append(sub_id)
        timeout_id_holder.append(GLib.timeout_add_seconds(20, on_timeout))

        start_opts = {"handle_token": GLib.Variant("s", _portal_token("start"))}
        proxy.call_sync(
            "Start",
            GLib.Variant("(osa{sv})", (session_path, "", start_opts)),
            Gio.DBusCallFlags.NONE,
            5000,
            None,
        )
    except Exception as exc:
        fail(str(exc))


def request_background_portal(
    autostart: bool,
    reason: str,
    on_done: Optional[Callable[[bool, str], None]] = None,
) -> None:
    """Requests Flatpak background execution via `org.freedesktop.portal.Background`."""
    try:
        from gi.repository import Gio, GLib
    except Exception as exc:
        if on_done:
            on_done(False, str(exc))
        return

    def _on_reply(proxy, result) -> None:
        try:
            proxy.call_finish(result)
            if on_done:
                on_done(True, "")
        except Exception as exc:
            if on_done:
                on_done(False, str(exc))

    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        proxy = Gio.DBusProxy.new_sync(
            bus,
            Gio.DBusProxyFlags.NONE,
            None,
            "org.freedesktop.portal.Desktop",
            "/org/freedesktop/portal/desktop",
            "org.freedesktop.portal.Background",
            None,
        )
        opts = {
            "handle_token": GLib.Variant("s", _portal_token("bg")),
            "reason": GLib.Variant("s", reason),
            "autostart": GLib.Variant("b", autostart),
            "commandline": GLib.Variant("as", ["waktu-solat", "--background"]),
        }
        proxy.call(
            "RequestBackground",
            GLib.Variant("(sa{sv})", ("", opts)),
            Gio.DBusCallFlags.NONE,
            10000,
            None,
            _on_reply,
        )
    except Exception as exc:
        if on_done:
            on_done(False, str(exc))
