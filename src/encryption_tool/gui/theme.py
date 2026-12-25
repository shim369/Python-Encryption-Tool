"""配色「紺と銀」と寸法。画面の色はすべてここで決める。"""

from collections.abc import Collection
from tkinter import font as tkfont
from typing import Final

WIDTH: Final = 960
STAGE_HEIGHT: Final = 480
TRAY_HEIGHT: Final = 164

INK: Final = "#12264A"
TRAY: Final = "#FFFFFF"
QUIET: Final = "#E6EEF7"
QUIET_HOVER: Final = "#D3E0EF"
DAY: Final = "#DCE7F3"
NIGHT: Final = "#0C1A33"
NIGHT_INK: Final = "#E4EEFA"
SILVER: Final = "#BCC7D4"
SILVER_LIGHT: Final = "#F2F6FA"
SILVER_EDGE: Final = "#4A5668"
SILVER_GROOVE: Final = "#7F8C9D"
STEEL: Final = "#CDD4DD"
STEEL_EDGE: Final = "#7F8898"
PAPER: Final = "#FFFFFF"
PAPER_RULE: Final = "#EDF1F6"
BODY: Final = "#1F4480"
BODY_HOVER: Final = "#17366A"
BODY_LIGHT: Final = "#5C86C6"
RECESS: Final = "#091325"
CIPHER: Final = "#0A1529"
CIPHER_RULE: Final = "#1B2A46"
YELLOW: Final = "#FFD24D"
PIN: Final = "#5F83BD"
SHEAR: Final = "#3C5683"

_SERIF = ("Hiragino Mincho ProN", "Yu Mincho", "游明朝", "Noto Serif CJK JP", "Noto Serif JP", "IPAPMincho")
_SANS = ("Hiragino Maru Gothic ProN", "BIZ UDPGothic", "Yu Gothic UI", "Noto Sans CJK JP", "Noto Sans JP", "IPAPGothic")


def _pick(wanted: tuple[str, ...], installed: Collection[str]) -> str:
    return next((name for name in wanted if name in installed), "TkDefaultFont")


def heading_family(installed: Collection[str]) -> str:
    """見出し用の明朝体。Mac / Windows / Linux に最初から入っているものを順に探す"""
    family = _pick(_SERIF, installed)
    return body_family(installed) if family == "TkDefaultFont" else family


def body_family(installed: Collection[str]) -> str:
    return _pick(_SANS, installed)


def text_lift(font: tkfont.Font) -> int:
    """文字を上下の中央に見せるために、持ち上げるピクセル数。

    ヒラギノのように行の上側に余白が多いフォントは、行を中央に置くと字面が下に寄る。
    字面の中心は、ベースラインから文字の大きさの 0.38 倍だけ上にあるとみなす。
    """
    metrics = font.metrics()
    glyph_center = metrics["ascent"] - 0.38 * abs(font.cget("size"))
    return max(0, round(glyph_center - metrics["linespace"] / 2))
