# Waktu Solat (Linux — GTK4 / Libadwaita Flatpak)

Native Linux port of **Waktu Solat / PrayerTimesWidget v1.8.1**, written in pure Python stdlib + GTK4 / Libadwaita with **zero PyPI dependencies** and **no network permission required** inside the Flatpak sandbox.

## Features (Full v1.8.1 Parity)
- **100% Offline Astronomical Math:** USNO/Meeus solar equations matching Android `PrayerTimeCalculator.kt` with 8 calculation conventions (**JAKIM** default with `+2/-1/+2/+2/+2/+2` ihtiyat offsets, MUIS, MWL, ISNA, Egypt, Umm Al-Qura, Karachi, Diyanet), Standard/Hanafi Asr, and 4 high-latitude rules.
- **Offline Hijri Date:** Umm Al-Qura / Islamic civil calendar in Bahasa Melayu (default) and English.
- **All 14 Themes (Light & Dark):** Dynamic (GNOME/Linux system accent color when supported on Libadwaita 1.6+), Manchester United, Liquid Glass, Auni Izzah, **Boston Celtics (Default)**, **Umar Pasha** (Cairo 5×7 dot-matrix clock + `#D71921` red dot), IBM Carbon (sharp 2px), Samsung One UI, Vivo OriginOS, OPPO ColorOS, HONOR MagicOS, Ubuntu (Yaru), Fedora (Libadwaita), and **Xiaomi HyperOS** (`#FF6900`).
- **7 Bundled SIL OFL 1.1 Variable Fonts:** `Figtree`, `Rubik`, `Red Hat Display`, `Space Grotesk`, `Plus Jakarta Sans`, `Outfit`, and `DM Sans` (with `OFL-LICENSES.txt`).
- **Compact Draggable Desktop Widget Mode (`--widget`):** Slim desktop widget strip showing city, Hijri date, hero countdown, dot-matrix / OFL clock, and 6-prayer grid.
- **StandBy Desk Clock (`--standby`):** Fullscreen-capable 2-pane landscape clock with **AMOLED Night Red Mode** (`#000000` / `#E03A2E`) and deterministic per-minute OLED burn-in shift (`[-8, +8]`).
- **Qibla Bearing Dial (`--qibla`):** Cairo compass dial with great-circle bearing, Haversine distance to the Kaaba, localized cardinals, heading slider (`0°–359°`), Snap to Qibla, and ±5° alignment highlight.
- **Native Desktop Integration:**
  - `Gio.Notification` prayer alerts (skips Sunrise) with expanded next-prayer line, Dismiss action, and synthesized 2-tone message notification chime (`pw-play` / `paplay` / `canberra-gtk-play` / `aplay`).
  - XDG Desktop Portals (`org.freedesktop.portal.Location` & `org.freedesktop.portal.Background`) for optional location detection and background reminders.
  - Desktop launcher quick actions for **Compact Widget Mode**, **Qibla Compass**, and **StandBy Desk Clock**.

## Install the Flatpak Bundle (From GitHub Actions)
1. Open the **Actions** tab on GitHub and download the `WaktuSolat-v1.8.1-x86_64.flatpak` artifact from the latest passing build.
2. Install it locally:
   ```bash
   flatpak install --user WaktuSolat-v1.8.1-x86_64.flatpak
   flatpak run io.github.wariola.prayertimes
   ```
   Optional flags: `--widget`, `--qibla`, `--standby`, `--background`.

## Build Locally with `flatpak-builder`
```bash
flatpak install flathub org.gnome.Platform//47 org.gnome.Sdk//47
flatpak-builder --user --install --force-clean build-flatpak io.github.wariola.prayertimes.yml
```

## Run Locally Without Flatpak
Requires `python3-gi`, `python3-gi-cairo`, `gir1.2-gtk-4.0`, and `gir1.2-adw-1`:
```bash
./run-local.sh
```

## License
Application code is licensed under **GPL-3.0-or-later** (see `LICENSE`).
Bundled fonts under `data/fonts/` are unmodified upstream **SIL Open Font License 1.1** variable TTFs (see `data/fonts/OFL-LICENSES.txt`).
