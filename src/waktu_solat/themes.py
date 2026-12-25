"""All 14 Waktu Solat v1.8.1 themes, SIL OFL 1.1 font loading, and strict GTK4 CSS generator."""

from __future__ import annotations

import colorsys
import ctypes
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .dot_matrix import hex_to_rgba
from .models import AppLanguage


@dataclass(frozen=True)
class ThemePalette:
    surface: str
    border: str
    hero_start: str
    hero_end: str
    hero_border: str
    hero_text: str
    hero_sub: str
    hero_gold: str
    item_bg: str
    pill_bg: str
    pill_text: str
    text_primary: str
    text_secondary: str
    text_passed: str
    icon: str
    app_bg: str
    app_card: str


@dataclass(frozen=True)
class ThemeDefinition:
    key: str
    club_name: str
    club_name_ms: str
    classic_name: str
    classic_name_ms: str
    desc_en: str
    desc_ms: str
    corner_radius: int
    hero_radius: int
    item_radius: int
    uses_glass: bool
    font_file: Optional[str]
    font_family: str
    font_label: str
    letter_spacing: str
    swatch: tuple[str, str]
    light: ThemePalette
    dark: ThemePalette

    def label(self, language: AppLanguage = AppLanguage.MALAY, use_club_names: bool = True) -> str:
        if use_club_names:
            return self.club_name_ms if language == AppLanguage.MALAY else self.club_name
        return self.classic_name_ms if language == AppLanguage.MALAY else self.classic_name

    def description(self, language: AppLanguage = AppLanguage.MALAY) -> str:
        return self.desc_ms if language == AppLanguage.MALAY else self.desc_en


# Exact family strings verified via `fc-query --format='%{family}' data/fonts/*.ttf`
_DEFAULT_FONT_STACK = 'sans-serif'

THEMES: tuple[ThemeDefinition, ...] = (
    ThemeDefinition(
        key="DYNAMIC",
        club_name="Dynamic (Material You)",
        club_name_ms="Dinamik (Material You)",
        classic_name="Dynamic (Material You)",
        classic_name_ms="Dinamik (Material You)",
        desc_en="Adapts automatically to your GNOME/Linux system accent color",
        desc_ms="Menyesuaikan warna secara automatik mengikut aksen sistem Linux",
        corner_radius=20,
        hero_radius=16,
        item_radius=12,
        uses_glass=False,
        font_file=None,
        font_family=_DEFAULT_FONT_STACK,
        font_label="System Sans",
        letter_spacing="0em",
        swatch=("#4F5D95", "#B8C4FF"),
        light=ThemePalette(
            surface="#FCF8FF", border="#DFE0EE",
            hero_start="#435189", hero_end="#606FA8", hero_border="rgba(255, 255, 255, 0.25)",
            hero_text="#FFFFFF", hero_sub="#E2E4FF", hero_gold="#F4D8FF",
            item_bg="#F1EFF8", pill_bg="#435189", pill_text="#FFFFFF",
            text_primary="#1A1B23", text_secondary="#585A6C", text_passed="#999BAC",
            icon="#435189", app_bg="#F7F4FC", app_card="#FFFFFF",
        ),
        dark=ThemePalette(
            surface="#15161E", border="#333548",
            hero_start="#344175", hero_end="#4A5991", hero_border="rgba(184, 196, 255, 0.28)",
            hero_text="#F4F5FF", hero_sub="#D6D9FA", hero_gold="#E8C5FF",
            item_bg="#20222E", pill_bg="#B8C4FF", pill_text="#111A42",
            text_primary="#E8E9F4", text_secondary="#B8BAD0", text_passed="#6D6F82",
            icon="#B8C4FF", app_bg="#0F1017", app_card="#1A1B25",
        ),
    ),
    ThemeDefinition(
        key="CRIMSON_NOIR",
        club_name="Manchester United",
        club_name_ms="Manchester United",
        classic_name="Crimson Noir",
        classic_name_ms="Merah & Hitam",
        desc_en="Bold #DA291C red, pitch black & crest gold",
        desc_ms="Merah #DA291C, hitam arang & emas lencana",
        corner_radius=18,
        hero_radius=14,
        item_radius=10,
        uses_glass=False,
        font_file=None,
        font_family=_DEFAULT_FONT_STACK,
        font_label="System Sans",
        letter_spacing="0em",
        swatch=("#DA291C", "#111113"),
        light=ThemePalette(
            surface="#FCFBFB", border="#E5D9DA",
            hero_start="#A61914", hero_end="#DA291C", hero_border="rgba(218, 41, 28, 0.30)",
            hero_text="#FFFFFF", hero_sub="#FCE1DF", hero_gold="#FDE047",
            item_bg="#F4EFEF", pill_bg="#DA291C", pill_text="#FFFFFF",
            text_primary="#141414", text_secondary="#5E5556", text_passed="#A69D9E",
            icon="#DA291C", app_bg="#F4F2F2", app_card="#FFFFFF",
        ),
        dark=ThemePalette(
            surface="#111113", border="#381B1A",
            hero_start="#181414", hero_end="#B81D13", hero_border="rgba(218, 41, 28, 0.42)",
            hero_text="#FFFFFF", hero_sub="#F5D0CE", hero_gold="#FBE122",
            item_bg="#1B1819", pill_bg="#DA291C", pill_text="#FFFFFF",
            text_primary="#F8F6F6", text_secondary="#B8ACAD", text_passed="#6E6364",
            icon="#F04438", app_bg="#09090A", app_card="#151314",
        ),
    ),
    ThemeDefinition(
        key="GLASS",
        club_name="Liquid Glass",
        club_name_ms="Liquid Glass",
        classic_name="Liquid Glass",
        classic_name_ms="Kaca Cecair",
        desc_en="Translucent specular frost surfaces & ocean gold accents",
        desc_ms="Permukaan kaca lutsinar berkilau & aksen emas lembut",
        corner_radius=20,
        hero_radius=16,
        item_radius=12,
        uses_glass=True,
        font_file=None,
        font_family=_DEFAULT_FONT_STACK,
        font_label="System Sans",
        letter_spacing="0em",
        swatch=("#38BDF8", "#FDE08D"),
        light=ThemePalette(
            surface="rgba(255, 255, 255, 0.80)", border="rgba(184, 212, 228, 0.85)",
            hero_start="#0F2636", hero_end="#18485C", hero_border="rgba(255, 255, 255, 0.36)",
            hero_text="#FFFFFF", hero_sub="#DCEFF7", hero_gold="#FFE08A",
            item_bg="rgba(232, 243, 249, 0.78)", pill_bg="#0F2636", pill_text="#FFFFFF",
            text_primary="#0E1F2A", text_secondary="#2C4657", text_passed="#5F7785",
            icon="#0F2636", app_bg="#EBF3F7", app_card="rgba(255, 255, 255, 0.86)",
        ),
        dark=ThemePalette(
            surface="rgba(16, 28, 38, 0.86)", border="rgba(255, 255, 255, 0.22)",
            hero_start="#1A3042", hero_end="#0F2230", hero_border="rgba(255, 255, 255, 0.26)",
            hero_text="#FFFFFF", hero_sub="#D6E6F2", hero_gold="#FDE08D",
            item_bg="rgba(255, 255, 255, 0.10)", pill_bg="#FDE08D", pill_text="#111820",
            text_primary="#F8FBFF", text_secondary="#CBD9E6", text_passed="#7D92A6",
            icon="#FDE08D", app_bg="#0B1218", app_card="#131E27",
        ),
    ),
    ThemeDefinition(
        key="AUNI_IZZAH",
        club_name="Auni Izzah",
        club_name_ms="Auni Izzah",
        classic_name="Auni Izzah",
        classic_name_ms="Auni Izzah",
        desc_en="Elegant rose pink & warm gold accents",
        desc_ms="Merah jambu mawar eksklusif & emas lembut",
        corner_radius=20,
        hero_radius=16,
        item_radius=12,
        uses_glass=False,
        font_file=None,
        font_family=_DEFAULT_FONT_STACK,
        font_label="System Sans",
        letter_spacing="0em",
        swatch=("#B83264", "#F8BBD0"),
        light=ThemePalette(
            surface="#FDF7F9", border="#F0D5DF",
            hero_start="#AD2E5E", hero_end="#D95384", hero_border="rgba(255, 229, 163, 0.45)",
            hero_text="#FFFFFF", hero_sub="#FCE4ED", hero_gold="#FFE5A3",
            item_bg="#F8E8EE", pill_bg="#B83264", pill_text="#FFFFFF",
            text_primary="#2B111C", text_secondary="#7A485B", text_passed="#B68E9E",
            icon="#B83264", app_bg="#FAF1F5", app_card="#FFFFFF",
        ),
        dark=ThemePalette(
            surface="#1B1116", border="#3B232F",
            hero_start="#7E1F46", hero_end="#B83B6B", hero_border="rgba(235, 107, 155, 0.35)",
            hero_text="#FFF5F9", hero_sub="#F5C7DA", hero_gold="#FFE2A8",
            item_bg="#271820", pill_bg="#EB6B9B", pill_text="#240913",
            text_primary="#FCEEF3", text_secondary="#C99CAE", text_passed="#7A5766",
            icon="#F48CB2", app_bg="#130B0F", app_card="#1F1319",
        ),
    ),
    ThemeDefinition(
        key="EMERALD",
        club_name="Boston Celtics",
        club_name_ms="Boston Celtics",
        classic_name="Emerald & Gold",
        classic_name_ms="Zamrud & Emas",
        desc_en="Official #007A33 green, #BA9653 gold, crisp white & black (Default)",
        desc_ms="Hijau Celtics #007A33, emas #BA9653, putih & hitam (Lalai)",
        corner_radius=18,
        hero_radius=14,
        item_radius=10,
        uses_glass=False,
        font_file=None,
        font_family=_DEFAULT_FONT_STACK,
        font_label="System Sans",
        letter_spacing="0em",
        swatch=("#007A33", "#BA9653"),
        light=ThemePalette(
            surface="#FFFFFF", border="#CEE0D5",
            hero_start="#007A33", hero_end="#005A25", hero_border="rgba(186, 150, 83, 0.45)",
            hero_text="#FFFFFF", hero_sub="#D7F2E2", hero_gold="#F2D28B",
            item_bg="#F0F6F2", pill_bg="#007A33", pill_text="#FFFFFF",
            text_primary="#111813", text_secondary="#465A4E", text_passed="#8FA095",
            icon="#007A33", app_bg="#F2F6F3", app_card="#FFFFFF",
        ),
        dark=ThemePalette(
            surface="#0E120F", border="#1F3627",
            hero_start="#072B16", hero_end="#007A33", hero_border="rgba(186, 150, 83, 0.42)",
            hero_text="#FFFFFF", hero_sub="#CDECD9", hero_gold="#E6C37A",
            item_bg="#151E18", pill_bg="#007A33", pill_text="#FFFFFF",
            text_primary="#F4F8F5", text_secondary="#A8BEB0", text_passed="#5C7064",
            icon="#24B45E", app_bg="#070908", app_card="#121814",
        ),
    ),
    ThemeDefinition(
        key="UMAR_PASHA",
        club_name="Umar Pasha",
        club_name_ms="Umar Pasha",
        classic_name="Umar Pasha",
        classic_name_ms="Umar Pasha",
        desc_en="Pure monochrome, 5×7 dot-matrix clock & #D71921 red dot",
        desc_ms="Monokrom tulen, jam dot-matrix 5×7 & titik merah #D71921",
        corner_radius=24,
        hero_radius=16,
        item_radius=12,
        uses_glass=False,
        font_file=None,
        font_family="monospace",
        font_label="Dot-Matrix + Mono",
        letter_spacing="0.02em",
        swatch=("#000000", "#D71921"),
        light=ThemePalette(
            surface="#FFFFFF", border="#D8D8D8",
            hero_start="#F4F4F4", hero_end="#F4F4F4", hero_border="#DCDCDC",
            hero_text="#000000", hero_sub="#666666", hero_gold="#000000",
            item_bg="#F4F4F4", pill_bg="#D71921", pill_text="#FFFFFF",
            text_primary="#000000", text_secondary="#6E7070", text_passed="#B1B3B3",
            icon="#000000", app_bg="#F4F4F4", app_card="#FFFFFF",
        ),
        dark=ThemePalette(
            surface="#0A0A0A", border="#262626",
            hero_start="#141414", hero_end="#141414", hero_border="#2C2C2C",
            hero_text="#FFFFFF", hero_sub="#B1B3B3", hero_gold="#FFFFFF",
            item_bg="#141414", pill_bg="#D71921", pill_text="#FFFFFF",
            text_primary="#FFFFFF", text_secondary="#B1B3B3", text_passed="#555757",
            icon="#FFFFFF", app_bg="#000000", app_card="#121212",
        ),
    ),
    ThemeDefinition(
        key="IBM_CARBON",
        club_name="IBM Carbon",
        club_name_ms="IBM Carbon",
        classic_name="Carbon Grid",
        classic_name_ms="Grid Karbon",
        desc_en="Sharp 2px corners, Gray 100/90 scale & #0F62FE IBM Blue",
        desc_ms="Bucu tajam 2px, skala kelabu industri & biru #0F62FE",
        corner_radius=2,
        hero_radius=2,
        item_radius=2,
        uses_glass=False,
        font_file=None,
        font_family=_DEFAULT_FONT_STACK,
        font_label="System Sans",
        letter_spacing="0em",
        swatch=("#161616", "#0F62FE"),
        light=ThemePalette(
            surface="#FFFFFF", border="#E0E0E0",
            hero_start="#F4F4F4", hero_end="#F4F4F4", hero_border="#C6C6C6",
            hero_text="#161616", hero_sub="#525252", hero_gold="#0F62FE",
            item_bg="#F4F4F4", pill_bg="#0F62FE", pill_text="#FFFFFF",
            text_primary="#161616", text_secondary="#525252", text_passed="#8D8D8D",
            icon="#0F62FE", app_bg="#F4F4F4", app_card="#FFFFFF",
        ),
        dark=ThemePalette(
            surface="#161616", border="#393939",
            hero_start="#262626", hero_end="#262626", hero_border="#525252",
            hero_text="#F4F4F4", hero_sub="#C6C6C6", hero_gold="#78A9FF",
            item_bg="#262626", pill_bg="#0F62FE", pill_text="#FFFFFF",
            text_primary="#F4F4F4", text_secondary="#C6C6C6", text_passed="#6F6F6F",
            icon="#78A9FF", app_bg="#161616", app_card="#262626",
        ),
    ),
    ThemeDefinition(
        key="ONE_UI",
        club_name="Samsung One UI",
        club_name_ms="Samsung One UI",
        classic_name="One Slate",
        classic_name_ms="Batu Satu",
        desc_en="26px Matte Pebble squircles, One UI blue & DM Sans (OFL)",
        desc_ms="Squircle 26px Matte Pebble, biru One UI & fon DM Sans (OFL)",
        corner_radius=26,
        hero_radius=20,
        item_radius=14,
        uses_glass=False,
        font_file="DMSans-Variable.ttf",
        font_family='"DM Sans", sans-serif',
        font_label="DM Sans (OFL)",
        letter_spacing="-0.01em",
        swatch=("#0381FE", "#26282E"),
        light=ThemePalette(
            surface="#FCFCFE", border="#E6E8EE",
            hero_start="#EAF2FF", hero_end="#EAF2FF", hero_border="#D6E4FF",
            hero_text="#111214", hero_sub="#536074", hero_gold="#0381FE",
            item_bg="#F2F4F8", pill_bg="#0381FE", pill_text="#FFFFFF",
            text_primary="#111214", text_secondary="#5F6368", text_passed="#9AA0A6",
            icon="#0381FE", app_bg="#F4F5F8", app_card="#FFFFFF",
        ),
        dark=ThemePalette(
            surface="#1C1C1E", border="#2C2C2E",
            hero_start="#26282E", hero_end="#26282E", hero_border="#343844",
            hero_text="#F5F5F7", hero_sub="#A1A6B3", hero_gold="#529BFF",
            item_bg="#141416", pill_bg="#387AFF", pill_text="#FFFFFF",
            text_primary="#F5F5F7", text_secondary="#A1A1A6", text_passed="#636366",
            icon="#529BFF", app_bg="#000000", app_card="#1C1C1E",
        ),
    ),
    ThemeDefinition(
        key="ORIGIN_OS",
        club_name="Vivo OriginOS",
        club_name_ms="Vivo OriginOS",
        classic_name="Atomic Coral",
        classic_name_ms="Atom Karang",
        desc_en="Frosted atomic cards, coral hero & Outfit (OFL)",
        desc_ms="Kad atom kabur, oren karang & fon Outfit (OFL)",
        corner_radius=24,
        hero_radius=18,
        item_radius=12,
        uses_glass=True,
        font_file="Outfit-Variable.ttf",
        font_family='"Outfit", sans-serif',
        font_label="Outfit (OFL)",
        letter_spacing="-0.01em",
        swatch=("#FF5D38", "#3D6BFF"),
        light=ThemePalette(
            surface="#F9F9FC", border="#E4E7F2",
            hero_start="#FF643B", hero_end="#FF8A50", hero_border="rgba(255, 255, 255, 0.40)",
            hero_text="#FFFFFF", hero_sub="#FFF0E8", hero_gold="#FFF7CC",
            item_bg="#F0F2FA", pill_bg="#2B5BFF", pill_text="#FFFFFF",
            text_primary="#1A1C24", text_secondary="#585E70", text_passed="#98A0B3",
            icon="#FF5D38", app_bg="#F6F7FC", app_card="#FFFFFF",
        ),
        dark=ThemePalette(
            surface="#161822", border="rgba(255, 255, 255, 0.16)",
            hero_start="#D94524", hero_end="#FF6B42", hero_border="rgba(255, 140, 104, 0.34)",
            hero_text="#FFFFFF", hero_sub="#FFE8DF", hero_gold="#FFF2B2",
            item_bg="rgba(255, 255, 255, 0.09)", pill_bg="#4E7BFF", pill_text="#FFFFFF",
            text_primary="#F7F8FC", text_secondary="#B8BFD4", text_passed="#6D748B",
            icon="#FF7D59", app_bg="#0D0F18", app_card="#1A1D2A",
        ),
    ),
    ThemeDefinition(
        key="COLOR_OS",
        club_name="OPPO ColorOS",
        club_name_ms="OPPO ColorOS",
        classic_name="Aquamorphic",
        classic_name_ms="Akuamorfik",
        desc_en="Jade & aquamorphic mint glass with Plus Jakarta Sans (OFL)",
        desc_ms="Kaca jed & pudina akuamorfik dengan Plus Jakarta Sans (OFL)",
        corner_radius=24,
        hero_radius=18,
        item_radius=12,
        uses_glass=True,
        font_file="PlusJakartaSans-Variable.ttf",
        font_family='"Plus Jakarta Sans", sans-serif',
        font_label="Plus Jakarta Sans (OFL)",
        letter_spacing="-0.01em",
        swatch=("#008767", "#12BD9B"),
        light=ThemePalette(
            surface="#F7FCFA", border="#D2EAE3",
            hero_start="#008767", hero_end="#12BD9B", hero_border="rgba(255, 255, 255, 0.40)",
            hero_text="#FFFFFF", hero_sub="#D8FFF4", hero_gold="#FFF7C2",
            item_bg="#ECF9F5", pill_bg="#009973", pill_text="#FFFFFF",
            text_primary="#0B241E", text_secondary="#416B60", text_passed="#86ACA2",
            icon="#009973", app_bg="#EFF7F5", app_card="#FFFFFF",
        ),
        dark=ThemePalette(
            surface="#0F1C1A", border="rgba(92, 230, 200, 0.22)",
            hero_start="#006E54", hero_end="#0FA184", hero_border="rgba(76, 232, 200, 0.34)",
            hero_text="#FFFFFF", hero_sub="#CCFBF0", hero_gold="#FFF3B0",
            item_bg="rgba(255, 255, 255, 0.08)", pill_bg="#19D4A4", pill_text="#05221A",
            text_primary="#ECFBF7", text_secondary="#9BC7BC", text_passed="#557870",
            icon="#2BE0B2", app_bg="#0A1210", app_card="#12201D",
        ),
    ),
    ThemeDefinition(
        key="HONOR_MAGIC",
        club_name="HONOR MagicOS",
        club_name_ms="HONOR MagicOS",
        classic_name="Magic Prism",
        classic_name_ms="Prisma Magik",
        desc_en="Prism amethyst & orchid glass with Space Grotesk (OFL)",
        desc_ms="Kaca ametis & orkid prisma dengan Space Grotesk (OFL)",
        corner_radius=22,
        hero_radius=18,
        item_radius=12,
        uses_glass=True,
        font_file="SpaceGrotesk-Variable.ttf",
        font_family='"Space Grotesk", sans-serif',
        font_label="Space Grotesk (OFL)",
        letter_spacing="-0.02em",
        swatch=("#6A2CE2", "#C034B8"),
        light=ThemePalette(
            surface="#FDFBFF", border="#E8DCF7",
            hero_start="#6A2CE2", hero_end="#C034B8", hero_border="rgba(255, 255, 255, 0.42)",
            hero_text="#FFFFFF", hero_sub="#F6E3FF", hero_gold="#FFF0C2",
            item_bg="#F5EEFF", pill_bg="#7C3AED", pill_text="#FFFFFF",
            text_primary="#1E132B", text_secondary="#62507A", text_passed="#A393B8",
            icon="#8B3DFF", app_bg="#F7F3FF", app_card="#FFFFFF",
        ),
        dark=ThemePalette(
            surface="#171124", border="rgba(208, 155, 255, 0.24)",
            hero_start="#5A22C8", hero_end="#A5269E", hero_border="rgba(224, 123, 255, 0.35)",
            hero_text="#FFFFFF", hero_sub="#F2D9FF", hero_gold="#FFE8B3",
            item_bg="rgba(255, 255, 255, 0.08)", pill_bg="#A855F7", pill_text="#FFFFFF",
            text_primary="#F8F4FF", text_secondary="#C4B3DB", text_passed="#73638A",
            icon="#C67BFF", app_bg="#0E0A16", app_card="#1A1328",
        ),
    ),
    ThemeDefinition(
        key="UBUNTU_YARU",
        club_name="Ubuntu",
        club_name_ms="Ubuntu",
        classic_name="Aubergine Orange",
        classic_name_ms="Terung & Oren",
        desc_en="Yaru: Canonical aubergine, #E95420 orange & Rubik (OFL)",
        desc_ms="Yaru: ungu terung, oren #E95420 & fon Rubik (OFL)",
        corner_radius=14,
        hero_radius=10,
        item_radius=8,
        uses_glass=False,
        font_file="Rubik-Variable.ttf",
        font_family='"Rubik", sans-serif',
        font_label="Rubik (OFL)",
        letter_spacing="-0.01em",
        swatch=("#E95420", "#77216F"),
        light=ThemePalette(
            surface="#FAFAFA", border="#DFDADC",
            hero_start="#77216F", hero_end="#E95420", hero_border="rgba(233, 84, 32, 0.28)",
            hero_text="#FFFFFF", hero_sub="#FFE4D1", hero_gold="#FFF3B8",
            item_bg="#F2EEF1", pill_bg="#E95420", pill_text="#FFFFFF",
            text_primary="#2C001E", text_secondary="#6B4C62", text_passed="#A895A3",
            icon="#E95420", app_bg="#F4F2F4", app_card="#FFFFFF",
        ),
        dark=ThemePalette(
            surface="#242424", border="#3D353B",
            hero_start="#300A24", hero_end="#77216F", hero_border="rgba(233, 84, 32, 0.34)",
            hero_text="#FFFFFF", hero_sub="#F3D5EA", hero_gold="#FF8B5E",
            item_bg="#2E2A2D", pill_bg="#E95420", pill_text="#FFFFFF",
            text_primary="#F7F7F7", text_secondary="#C5B8C2", text_passed="#776B74",
            icon="#F27144", app_bg="#181618", app_card="#262225",
        ),
    ),
    ThemeDefinition(
        key="FEDORA_ADWAITA",
        club_name="Fedora",
        club_name_ms="Fedora",
        classic_name="Fedora Cobalt",
        classic_name_ms="Kobalt Fedora",
        desc_en="GNOME Libadwaita: Fedora cobalt & Red Hat Display (OFL)",
        desc_ms="GNOME Libadwaita: biru kobalt & Red Hat Display (OFL)",
        corner_radius=16,
        hero_radius=12,
        item_radius=10,
        uses_glass=False,
        font_file="RedHatDisplay-Variable.ttf",
        font_family='"Red Hat Display", sans-serif',
        font_label="Red Hat Display (OFL)",
        letter_spacing="-0.01em",
        swatch=("#3C6EB4", "#294172"),
        light=ThemePalette(
            surface="#FAFAFA", border="#D8E0EB",
            hero_start="#294172", hero_end="#3C6EB4", hero_border="rgba(60, 110, 180, 0.30)",
            hero_text="#FFFFFF", hero_sub="#DCEBFF", hero_gold="#C8E6FF",
            item_bg="#EEF2F7", pill_bg="#3584E4", pill_text="#FFFFFF",
            text_primary="#1E2430", text_secondary="#536075", text_passed="#95A0B2",
            icon="#3584E4", app_bg="#F2F4F8", app_card="#FFFFFF",
        ),
        dark=ThemePalette(
            surface="#242424", border="#383C45",
            hero_start="#1B2D52", hero_end="#294172", hero_border="rgba(98, 160, 234, 0.32)",
            hero_text="#FFFFFF", hero_sub="#C8DDF7", hero_gold="#99C1F1",
            item_bg="#303030", pill_bg="#3584E4", pill_text="#FFFFFF",
            text_primary="#F6F6F7", text_secondary="#B5BAC4", text_passed="#6E7480",
            icon="#62A0EA", app_bg="#1E1E1E", app_card="#2B2B2B",
        ),
    ),
    ThemeDefinition(
        key="HYPER_OS",
        club_name="Xiaomi HyperOS",
        club_name_ms="Xiaomi HyperOS",
        classic_name="Hyper Glass",
        classic_name_ms="Kaca Hiper",
        desc_en="Soft Glass Titanium, #FF6900 accent & Figtree (OFL)",
        desc_ms="Soft Glass Titanium, aksen #FF6900 & fon Figtree (OFL)",
        corner_radius=24,
        hero_radius=18,
        item_radius=12,
        uses_glass=True,
        font_file="Figtree-Variable.ttf",
        font_family='"Figtree", sans-serif',
        font_label="Figtree (OFL)",
        letter_spacing="-0.01em",
        swatch=("#1E2636", "#FF6900"),
        light=ThemePalette(
            surface="#F7F8FA", border="#DCE1EB",
            hero_start="#1E2636", hero_end="#2F3B52", hero_border="rgba(255, 105, 0, 0.30)",
            hero_text="#FFFFFF", hero_sub="#D2DCEB", hero_gold="#FF9E44",
            item_bg="#EDF1F7", pill_bg="#FF6900", pill_text="#FFFFFF",
            text_primary="#161B24", text_secondary="#556072", text_passed="#939EAE",
            icon="#FF6900", app_bg="#F2F4F8", app_card="#FFFFFF",
        ),
        dark=ThemePalette(
            surface="#131720", border="rgba(255, 255, 255, 0.18)",
            hero_start="#1C2333", hero_end="#2E3950", hero_border="rgba(255, 105, 0, 0.32)",
            hero_text="#FFFFFF", hero_sub="#CBD6E8", hero_gold="#FF8A3D",
            item_bg="rgba(255, 255, 255, 0.09)", pill_bg="#FF6900", pill_text="#FFFFFF",
            text_primary="#F5F7FA", text_secondary="#A6B1C4", text_passed="#657085",
            icon="#FF7A1A", app_bg="#0B0E14", app_card="#161B26",
        ),
    ),
)

THEME_BY_KEY: dict[str, ThemeDefinition] = {t.key: t for t in THEMES}

_LEGACY_THEME_MAP: dict[str, str] = {
    "DESERT": "HONOR_MAGIC",
    "SAPPHIRE": "FEDORA_ADWAITA",
    "OBSIDIAN": "HYPER_OS",
    "HTC_SENSE": "HYPER_OS",
    "ANDALUSIA": "UBUNTU_YARU",
}


def theme_from_name(name: Optional[str], default: str = "EMERALD") -> ThemeDefinition:
    if not name:
        return THEME_BY_KEY[default]
    upper = name.strip().upper()
    upper = _LEGACY_THEME_MAP.get(upper, upper)
    return THEME_BY_KEY.get(upper, THEME_BY_KEY[default])


def _hsl_hex(h: float, s: float, l: float) -> str:
    r, g, b = colorsys.hls_to_rgb(h % 1.0, max(0.0, min(1.0, l)), max(0.0, min(1.0, s)))
    return f"#{int(round(r * 255)):02X}{int(round(g * 255)):02X}{int(round(b * 255)):02X}"


def _contrast_text_for(hex_color: str) -> str:
    r, g, b, _ = hex_to_rgba(hex_color)
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return "#0E1116" if lum > 0.58 else "#FFFFFF"


def resolve_dynamic_palette(
    is_dark: bool,
    accent_rgb: Optional[tuple[float, float, float]] = None,
) -> ThemePalette:
    if accent_rgb is None:
        base = THEME_BY_KEY["DYNAMIC"]
        return base.dark if is_dark else base.light

    r, g, b = (max(0.0, min(1.0, c)) for c in accent_rgb)
    h, _l, s = colorsys.rgb_to_hls(r, g, b)
    sat = max(0.28, min(0.78, s))

    if is_dark:
        pill_bg = _hsl_hex(h, sat * 0.90, 0.72)
        hero_start = _hsl_hex(h, sat * 0.55, 0.24)
        hero_end = _hsl_hex(h, sat * 0.60, 0.34)
        return ThemePalette(
            surface=_hsl_hex(h, sat * 0.22, 0.10),
            border=_hsl_hex(h, sat * 0.20, 0.23),
            hero_start=hero_start,
            hero_end=hero_end,
            hero_border=_hsl_hex(h, sat * 0.45, 0.42),
            hero_text="#F6F8FC",
            hero_sub=_hsl_hex(h, sat * 0.35, 0.86),
            hero_gold=_hsl_hex((h + 0.10) % 1.0, 0.80, 0.83),
            item_bg=_hsl_hex(h, sat * 0.20, 0.15),
            pill_bg=pill_bg,
            pill_text=_contrast_text_for(pill_bg),
            text_primary="#EEF1F6",
            text_secondary="#B2BAC8",
            text_passed="#687282",
            icon=pill_bg,
            app_bg=_hsl_hex(h, sat * 0.20, 0.07),
            app_card=_hsl_hex(h, sat * 0.22, 0.12),
        )

    pill_bg = _hsl_hex(h, sat * 0.80, 0.38)
    hero_start = _hsl_hex(h, sat * 0.70, 0.33)
    hero_end = _hsl_hex(h, sat * 0.65, 0.44)
    return ThemePalette(
        surface="#FFFFFF",
        border=_hsl_hex(h, sat * 0.22, 0.88),
        hero_start=hero_start,
        hero_end=hero_end,
        hero_border=_hsl_hex(h, sat * 0.45, 0.56),
        hero_text="#FFFFFF",
        hero_sub=_hsl_hex(h, sat * 0.45, 0.92),
        hero_gold=_hsl_hex((h + 0.10) % 1.0, 0.85, 0.86),
        item_bg=_hsl_hex(h, sat * 0.25, 0.95),
        pill_bg=pill_bg,
        pill_text=_contrast_text_for(pill_bg),
        text_primary="#151821",
        text_secondary="#525A6B",
        text_passed="#949BA8",
        icon=pill_bg,
        app_bg=_hsl_hex(h, sat * 0.20, 0.97),
        app_card="#FFFFFF",
    )


def resolve_palette(
    theme: ThemeDefinition,
    is_dark: bool,
    accent_rgb: Optional[tuple[float, float, float]] = None,
) -> ThemePalette:
    if theme.key == "DYNAMIC":
        return resolve_dynamic_palette(is_dark, accent_rgb)
    return theme.dark if is_dark else theme.light


def build_gtk_css(
    theme: ThemeDefinition,
    is_dark: bool,
    accent_rgb: Optional[tuple[float, float, float]] = None,
) -> str:
    """Generates strictly valid GTK4 CSS (no web-only properties like var/gap/backdrop-filter)."""
    p = resolve_palette(theme, is_dark, accent_rgb)
    cr = theme.corner_radius
    hr = theme.hero_radius
    ir = theme.item_radius
    font_rule = f"font-family: {theme.font_family};"
    tracking_rule = f"letter-spacing: {theme.letter_spacing};" if theme.letter_spacing != "0em" else ""
    hero_extra = f"border-left: 4px solid {p.pill_bg};" if theme.key == "IBM_CARBON" else ""
    slot_border = f"border: 1px solid {p.border};" if theme.key in ("UMAR_PASHA", "IBM_CARBON", "UBUNTU_YARU", "HYPER_OS") else "border: 1px solid transparent;"

    swatch_rules = []
    for t_def in THEMES:
        s0, s1 = t_def.swatch
        swatch_rules.append(
            f".ws-swatch-dot-{t_def.key.lower()} {{\n"
            f"  background-image: linear-gradient(135deg, {s0}, {s1});\n"
            f"  border-radius: 999px;\n"
            f"  border: 1px solid rgba(0, 0, 0, 0.18);\n"
            f"}}"
        )

    return "\n".join([
        f".ws-window, .ws-compact-root {{ background-color: {p.app_bg}; color: {p.text_primary}; {font_rule} {tracking_rule} }}",
        f".ws-headerbar {{ background-color: {p.app_card}; color: {p.text_primary}; border-bottom: 1px solid {p.border}; {font_rule} }}",
        f".ws-card {{ background-color: {p.app_card}; color: {p.text_primary}; border: 1px solid {p.border}; border-radius: {cr}px; padding: 14px; }}",
        f".ws-compact-card {{ background-color: {p.surface}; color: {p.text_primary}; border: 1px solid {p.border}; border-radius: {cr}px; padding: 14px; }}",
        f".ws-hero {{ background-image: linear-gradient(135deg, {p.hero_start}, {p.hero_end}); border: 1px solid {p.hero_border}; border-radius: {hr}px; padding: 18px; {hero_extra} }}",
        f".ws-hero-sub {{ color: {p.hero_sub}; font-size: 11px; font-weight: 700; letter-spacing: 0.08em; }}",
        f".ws-hero-title {{ color: {p.hero_text}; font-size: 24px; font-weight: 700; }}",
        f".ws-hero-clock {{ color: {p.hero_gold}; font-size: 32px; font-weight: 700; }}",
        f".ws-hero-countdown {{ color: {p.hero_sub}; font-size: 13px; font-weight: 500; }}",
        f".ws-slot {{ background-color: {p.item_bg}; {slot_border} border-radius: {ir}px; padding: 10px 12px; }}",
        f".ws-slot-active {{ background-color: {p.pill_bg}; border: 1px solid {p.pill_bg}; border-radius: {ir}px; padding: 10px 12px; }}",
        f".ws-slot-label {{ color: {p.text_secondary}; font-weight: 600; }}",
        f".ws-slot-time {{ color: {p.text_primary}; font-weight: 700; }}",
        f".ws-slot-passed {{ color: {p.text_passed}; font-weight: 500; }}",
        f".ws-slot-active-text {{ color: {p.pill_text}; font-weight: 700; }}",
        f".ws-text-primary {{ color: {p.text_primary}; }}",
        f".ws-text-secondary {{ color: {p.text_secondary}; }}",
        f".ws-section-title {{ color: {p.text_primary}; font-size: 14px; font-weight: 700; }}",
        f".ws-muted {{ color: {p.text_secondary}; font-size: 12px; }}",
        f".ws-badge {{ background-color: {p.item_bg}; color: {p.text_secondary}; border: 1px solid {p.border}; border-radius: {ir}px; padding: 3px 9px; font-size: 11px; font-weight: 700; }}",
        f".ws-pill-badge {{ background-color: {p.pill_bg}; color: {p.pill_text}; border-radius: {ir}px; padding: 3px 10px; font-size: 11px; font-weight: 700; }}",
        f".ws-pill-btn {{ background-color: {p.pill_bg}; background-image: none; color: {p.pill_text}; border: 1px solid {p.pill_bg}; border-radius: {ir}px; font-weight: 700; padding: 6px 14px; }}",
        f".ws-pill-btn:hover {{ opacity: 0.90; }}",
        f".ws-secondary-btn {{ background-color: {p.item_bg}; background-image: none; color: {p.text_primary}; border: 1px solid {p.border}; border-radius: {ir}px; font-weight: 600; padding: 6px 12px; }}",
        f".ws-secondary-btn:hover {{ border-color: {p.pill_bg}; }}",
        f".ws-swatch-btn {{ background-color: {p.item_bg}; background-image: none; color: {p.text_primary}; border: 1px solid {p.border}; border-radius: {ir}px; padding: 6px 8px; font-size: 12px; font-weight: 600; }}",
        f".ws-swatch-btn-active {{ background-color: {p.app_card}; background-image: none; color: {p.text_primary}; border: 2px solid {p.pill_bg}; border-radius: {ir}px; padding: 5px 7px; font-size: 12px; font-weight: 700; }}",
        ".ws-red-dot { background-color: #D71921; border-radius: 999px; min-width: 8px; min-height: 8px; }",
        f".ws-hero-progress trough {{ background-color: rgba(255, 255, 255, 0.22); border-radius: 999px; min-height: 5px; }}",
        f".ws-hero-progress progress {{ background-color: {p.hero_gold}; border-radius: 999px; min-height: 5px; }}",
        f".ws-standby-root {{ background-color: #060809; color: #FFFFFF; {font_rule} }}",
        f".ws-standby-red {{ background-color: #000000; color: #E03A2E; {font_rule} }}",
        f".ws-standby-box {{ background-color: rgba(255, 255, 255, 0.10); border: 1px solid rgba(255, 255, 255, 0.15); border-radius: 16px; padding: 16px; }}",
        f".ws-standby-red-box {{ background-color: #140504; border: 1px solid #3D100C; border-radius: 16px; padding: 16px; }}",
        f".ws-standby-slot {{ background-color: rgba(255, 255, 255, 0.08); border: 1px solid rgba(255, 255, 255, 0.14); border-radius: 12px; padding: 10px 12px; }}",
        f".ws-standby-red-slot {{ background-color: #120504; border: 1px solid #3D100C; border-radius: 12px; padding: 10px 12px; }}",
        f".ws-standby-slot-active {{ background-color: {p.pill_bg}; border: 1px solid {p.pill_bg}; border-radius: 12px; padding: 10px 12px; }}",
        ".ws-standby-red-slot-active { background-color: #2B0B08; border: 1px solid #5E1B14; border-radius: 12px; padding: 10px 12px; }",
        ".ws-standby-clock { font-size: 56px; font-weight: 700; color: #FFFFFF; }",
        ".ws-standby-red-clock { font-size: 56px; font-weight: 700; color: #E03A2E; }",
        ".ws-standby-muted { color: #B8C0C8; font-size: 13px; }",
        ".ws-standby-red-muted { color: #8F261E; font-size: 13px; }",
        f".ws-standby-gold {{ color: {p.hero_gold}; font-size: 24px; font-weight: 700; }}",
        ".ws-standby-red-gold { color: #E03A2E; font-size: 24px; font-weight: 700; }",
        ".ws-standby-red-active-text { color: #FF5A4E; font-weight: 700; }",
        f".ws-standby-progress trough {{ background-color: rgba(255, 255, 255, 0.18); border-radius: 999px; min-height: 6px; }}",
        f".ws-standby-progress progress {{ background-color: {p.pill_bg}; border-radius: 999px; min-height: 6px; }}",
        ".ws-standby-red-progress trough { background-color: #3D100C; border-radius: 999px; min-height: 6px; }",
        ".ws-standby-red-progress progress { background-color: #B82920; border-radius: 999px; min-height: 6px; }",
        ".ws-qibla-aligned { background-color: #16A34A; color: #FFFFFF; border-radius: 999px; padding: 5px 14px; font-weight: 700; }",
        f".ws-qibla-pending {{ background-color: {p.pill_bg}; color: {p.pill_text}; border-radius: 999px; padding: 5px 14px; font-weight: 700; }}",
        *swatch_rules,
    ]) + "\n"


def locate_font_dir() -> Optional[Path]:
    env_dir = os.environ.get("WAKTU_SOLAT_FONT_DIR")
    candidates = []
    if env_dir:
        candidates.append(Path(env_dir))
    here = Path(__file__).resolve()
    candidates.extend([
        here.parent.parent.parent / "data" / "fonts",
        Path("/app/share/fonts/waktu-solat"),
        Path("/usr/share/fonts/waktu-solat"),
        Path("/usr/local/share/fonts/waktu-solat"),
    ])
    for path in candidates:
        if path.is_dir() and any(path.glob("*.ttf")):
            return path
    return None


def register_local_fonts(font_dir: Optional[Path] = None) -> bool:
    """Registers bundled SIL OFL 1.1 TTF fonts with Fontconfig when running uninstalled locally."""
    target = font_dir or locate_font_dir()
    if target is None or not target.is_dir():
        return False
    try:
        lib = ctypes.CDLL("libfontconfig.so.1")
        lib.FcConfigAppFontAddDir.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        lib.FcConfigAppFontAddDir.restype = ctypes.c_int
        return bool(lib.FcConfigAppFontAddDir(None, os.fsencode(str(target))))
    except Exception:
        return False
