"""鍵と錠を描く Canvas。状態を受け取って描くだけで、暗号化の処理は知らない。"""

import math
import tkinter as tk
from collections.abc import Iterable
from tkinter import font as tkfont

from encryption_tool.gui import key_shape, theme
from encryption_tool.gui.motion import Pose, clamp, ease
from encryption_tool.i18n import Language, Text

COLUMNS = 16
ROWS = 4
_CELL_WIDTH, _CELL_HEIGHT = 25, 36
_GRID_X, _GRID_Y = 470, 202
_AXIS_Y = 422  # 鍵が回る軸
_SHEAR_Y = 398  # ピンがそろう高さ
_KEY_OUT, _KEY_TRAVEL = 36, 282
_FIRST_PIN = 461
_KEYHOLE = (570, 420)
_GLYPHS = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghkmnpqrstuvwxyz0123456789-_"

type Point = tuple[float, float]


def _noise(a: int, b: int) -> float:
    value = math.sin(a * 127.1 + b * 311.7) * 43758.5453
    return value - math.floor(value)


def _circle(cx: float, cy: float, radius: float, squash: float, steps: int = 48) -> list[Point]:
    angles = (math.tau * step / steps for step in range(steps + 1))
    return [(cx + radius * math.cos(angle), cy + radius * math.sin(angle) * squash) for angle in angles]


class LockScene(tk.Canvas):
    def __init__(self, master: tk.Misc, scale: float, heading_family: str, body_family: str, language: Language) -> None:
        super().__init__(
            master,
            width=round(theme.WIDTH * scale),
            height=round(theme.STAGE_HEIGHT * scale),
            background=theme.DAY,
            highlightthickness=0,
            borderwidth=0,
        )
        self._scale_factor = scale
        self._language = language
        self._heading_font = self._font(heading_family, 35, "bold")
        self._sub_font = self._font(body_family, 16)
        self._label_font = self._font(body_family, 15, "bold")
        self._cell_font = self._font(body_family, 21, "bold")
        self._plate_font = self._font(heading_family, 32, "bold")

        self._plain: tuple[str, ...] = ("",) * ROWS
        self._cipher: tuple[str, ...] = ("",) * ROWS
        self._key_teeth = (key_shape.REST,) * key_shape.TEETH
        self._lock_teeth = self._key_teeth
        self._texts: dict[str, str] = {}
        self._cell_state: dict[int, tuple[str, bool]] = {}
        self._night_radius = 0.0
        self._sunk = 0.0
        self._build()

    # =====================================================================
    # 外から渡す状態
    # =====================================================================
    def set_words(self, heading: str, sub: str) -> None:
        self._write("heading", heading, 58, self._heading_font, 440)
        self._write("sub", sub, 116, self._sub_font, 440)

    def set_language(self, language: Language) -> None:
        self._language = language
        self._write_label()

    def set_contents(self, plain: tuple[str, ...], cipher: tuple[str, ...]) -> None:
        self._plain, self._cipher = plain, cipher

    def set_teeth(self, key: tuple[float, ...], lock: tuple[float, ...]) -> None:
        """key は手元の鍵、lock は錠が受け付ける鍵の形"""
        self._key_teeth, self._lock_teeth = key, lock

    def is_dark_at(self, x: float, y: float) -> bool:
        return math.hypot(x - _KEYHOLE[0], y - _KEYHOLE[1]) < self._night_radius

    def draw(self, pose: Pose) -> None:
        self._draw_night(740 * ease(pose.scramble))
        self.move("lock", 0, (pose.clunk - self._sunk) * self._scale_factor)
        self._sunk = pose.clunk
        self._draw_shackle(pose)
        self._draw_cells(pose.scramble)
        self._draw_key(pose)
        self.itemconfigure("plate", text=Text("施錠中" if pose.shackle >= 0.5 else "解錠中").render(self._language))

    # =====================================================================
    # 組み立て（重なりの順に作る）
    # =====================================================================
    def _build(self) -> None:
        self.create_oval(0, 0, 0, 0, fill=theme.NIGHT, outline="", tags="night", state="hidden")
        self._write_label()

        for tag, color, width in (
            ("shackle_edge", theme.STEEL_EDGE, 38),
            ("shackle", theme.STEEL, 30),
            ("shackle_light", theme.SILVER_LIGHT, 6),
        ):
            self.create_line(
                0, 0, 0, 0, fill=color, width=width * self._scale_factor, capstyle="butt", joinstyle="round", tags=tag
            )

        self._box(437.5, 173.5, 902.5, 466.5, 36, theme.SILVER)
        self._box(442.5, 178.5, 897.5, 461.5, 31, theme.BODY)
        self.create_line(
            *self._flat([(476, 185), (864, 185)]),
            fill=theme.BODY_LIGHT,
            width=4 * self._scale_factor,
            capstyle="round",
            tags="lock",
        )
        self._box(458, 194, 882, 354, 12, theme.SILVER)
        cell_lift = theme.text_lift(self._cell_font)
        for index in range(ROWS * COLUMNS):
            row, column = divmod(index, COLUMNS)
            x, y = _GRID_X + column * _CELL_WIDTH, _GRID_Y + row * _CELL_HEIGHT
            corners = self._flat([(x, y), (x + _CELL_WIDTH, y + _CELL_HEIGHT)])
            self.create_rectangle(*corners, fill=theme.PAPER, outline=theme.PAPER_RULE, tags=("lock", f"cell{index}"))
            center_x, center_y = self._flat([(x + _CELL_WIDTH / 2, y + _CELL_HEIGHT / 2)])
            self.create_text(center_x, center_y - cell_lift, font=self._cell_font, fill=theme.INK, tags=("lock", f"char{index}"))

        self._box(434, 362, 708, 448, 10, theme.RECESS)
        plate_x, plate_y = self._flat([(802, 405)])
        plate_y -= theme.text_lift(self._plate_font)
        self.create_text(plate_x, plate_y, font=self._plate_font, fill="#FFFFFF", tags=("lock", "plate"))

        for index in range(key_shape.TEETH):
            self.create_line(0, 0, 0, 0, fill=theme.STEEL_EDGE, width=1.6 * self._scale_factor, tags=f"spring{index}")
            self.create_rectangle(0, 0, 0, 0, fill=theme.STEEL, outline="", tags=f"driver{index}")
        self.create_line(0, 0, 0, 0, width=2 * self._scale_factor, tags="shear")
        for index in range(key_shape.TEETH):
            self.create_rectangle(0, 0, 0, 0, outline="", tags=f"pin{index}")

        self.create_polygon(0, 0, 0, 0, 0, 0, fill=theme.SILVER, tags="blade")
        self.create_line(0, 0, 0, 0, fill=theme.SILVER_GROOVE, width=3 * self._scale_factor, tags="groove")
        self.create_polygon(0, 0, 0, 0, 0, 0, fill=theme.SILVER, outline="", tags="bow")
        self.create_line(0, 0, 0, 0, fill=theme.SILVER_LIGHT, width=4 * self._scale_factor, tags="bow_light")
        for tag in ("bow_outer", "bow_inner"):
            self.create_line(0, 0, 0, 0, fill=theme.SILVER_EDGE, width=2 * self._scale_factor, tags=tag)
        self.create_polygon(0, 0, 0, 0, 0, 0, fill=theme.YELLOW, tags="collar")
        for tag in ("blade", "collar"):
            self.itemconfigure(tag, outline=theme.SILVER_EDGE, width=2 * self._scale_factor, joinstyle="round")

    # =====================================================================
    # 毎フレームの描画
    # =====================================================================
    def _draw_night(self, radius: float) -> None:
        if radius == self._night_radius:
            return
        self._night_radius = radius
        (x, y) = _KEYHOLE
        self.coords("night", *self._flat([(x - radius, y - radius), (x + radius, y + radius)]))
        self.itemconfigure("night", state="normal" if radius > 0 else "hidden")
        for name in self._texts:
            self._recolor(name)

    def _draw_shackle(self, pose: Pose) -> None:
        top = -44 * (1 - pose.shackle) + pose.clunk
        arch = [(670 - 120 * math.cos(math.pi * step / 40), 170 - 100 * math.sin(math.pi * step / 40)) for step in range(41)]
        outer = [(550.0, 250.0), *arch, (790.0, 198.0)]
        inner = [(550.0, 250.0), *arch, (790.0, 196.0)]
        light = [(543.0, 250.0)] + [
            (670 - 127 * math.cos(math.pi * step / 40), 170 - 107 * math.sin(math.pi * step / 40)) for step in range(21)
        ]
        for tag, points in (("shackle_edge", outer), ("shackle", inner), ("shackle_light", light)):
            self.coords(tag, *self._flat((x, y + top) for x, y in points))

    def _draw_cells(self, scramble: float) -> None:
        for index in range(ROWS * COLUMNS):
            row, column = divmod(index, COLUMNS)
            # 鍵穴に近い左下から順に変わる
            delay = math.hypot(column - 1, (ROWS - row) * 1.6) / COLUMNS * 0.62 + _noise(index, 5) * 0.08
            local = clamp((scramble - delay) / 0.24)
            if local <= 0:
                char = self._plain[row][column : column + 1]
            elif local >= 1:
                char = self._cipher[row][column : column + 1]
            else:
                char = _GLYPHS[int(_noise(index, int(local * 6)) * len(_GLYPHS))]
            state = (char, local > 0.15)
            if self._cell_state.get(index) == state:
                continue
            self._cell_state[index] = state
            fill, rule, ink = (
                (theme.CIPHER, theme.CIPHER_RULE, theme.YELLOW) if state[1] else (theme.PAPER, theme.PAPER_RULE, theme.INK)
            )
            self.itemconfigure(f"cell{index}", fill=fill, outline=rule)
            self.itemconfigure(f"char{index}", text=char, fill=ink)

    def _draw_key(self, pose: Pose) -> None:
        key_x = _KEY_OUT + _KEY_TRAVEL * pose.slide + pose.shake
        sink, turn = pose.clunk, pose.turn
        pins: list[tuple[float, float, float]] = []
        aligned = pose.slide > 0.999 and not pose.shake
        for index, tooth in enumerate(self._lock_teeth):
            x: float = _FIRST_PIN + key_shape.TOOTH_WIDTH * index
            length = 26 - tooth
            top = max(390 - _AXIS_Y, 2 - key_shape.ridge(self._key_teeth, x - key_x) - length)
            aligned = aligned and abs(_AXIS_Y + top - _SHEAR_Y) < 0.6
            pins.append((x, top, length))

        for index, (x, top, length) in enumerate(pins):
            driver = _AXIS_Y + top - 24
            coil = [(x + (0 if step in (0, 6) else 5 if step % 2 else -5), 364 + (driver - 364) * step / 6) for step in range(7)]
            self.coords(f"spring{index}", *self._flat((cx, cy + sink) for cx, cy in coil))
            self.coords(f"driver{index}", *self._flat([(x - 7, driver + sink), (x + 7, driver + 24 + sink)]))
            ends = sorted((top * turn, (top + length) * turn))
            self.coords(f"pin{index}", *self._flat([(x - 7, _AXIS_Y + ends[0] + sink), (x + 7, _AXIS_Y + ends[1] + sink)]))
            self.itemconfigure(f"pin{index}", fill=theme.YELLOW if aligned else theme.PIN)
        self.coords("shear", *self._flat([(440, _SHEAR_Y + sink), (704, _SHEAR_Y + sink)]))
        self.itemconfigure("shear", fill=theme.YELLOW if aligned else theme.SHEAR)

        def place(points: Iterable[Point]) -> list[float]:
            return self._flat((key_x + x, _AXIS_Y + y * turn + sink) for x, y in points)

        self.coords("blade", *place(key_shape.blade_outline(self._key_teeth)))
        self.coords("groove", *place([(136, 10), (366, 10)]))
        outer, inner = _circle(52, 0, 50, 1), _circle(52, 0, 26, 1)
        self.coords("bow", *place([*outer, *reversed(inner)]))
        self.coords("bow_light", *place(_circle(52, 0, 38, 1)))
        self.coords("bow_outer", *place(outer))
        self.coords("bow_inner", *place(inner))
        self.coords("collar", *place([(114, -25), (130, -25), (130, 25), (114, 25)]))

    # =====================================================================
    # 文字。背景が暗くなるのに合わせて一文字ずつ色を替える
    # =====================================================================
    def _write_label(self) -> None:
        self._write("label", Text("パスワード（鍵の形が変わります）").render(self._language), 186, self._label_font, 440)

    def _write(self, name: str, text: str, top: float, font: tkfont.Font, width: float) -> None:
        text = self._shorten(text, font, width)
        if self._texts.get(name) == text:
            return
        self._texts[name] = text
        self.delete(name)
        x, y = 40 * self._scale_factor, (top + abs(font.cget("size")) / self._scale_factor * 0.7) * self._scale_factor
        for index, char in enumerate(text):
            self.create_text(x + font.measure(text[:index]), y, text=char, font=font, anchor="w", tags=name)
        self.tag_raise(name, "night")
        self._recolor(name)

    def _recolor(self, name: str) -> None:
        for item in self.find_withtag(name):
            left, top, right, bottom = (value / self._scale_factor for value in self.bbox(item))
            dark = self.is_dark_at((left + right) / 2, (top + bottom) / 2)
            self.itemconfigure(item, fill=theme.NIGHT_INK if dark else theme.INK)

    def _shorten(self, text: str, font: tkfont.Font, width: float) -> str:
        """長いファイル名は真ん中を省き、先頭と拡張子を残す"""
        limit = width * self._scale_factor
        if font.measure(text) <= limit:
            return text
        for keep in range(len(text) - 1, 1, -1):
            head = keep // 2
            short = f"{text[:head]}…{text[len(text) - (keep - head) :]}"
            if font.measure(short) <= limit:
                return short
        return "…"

    # =====================================================================
    # 部品
    # =====================================================================
    def _font(self, family: str, size: int, weight: str = "normal") -> tkfont.Font:
        # 負の値はピクセル指定。画面の拡大率に合わせて大きさをそろえる
        return tkfont.Font(
            self, family=family, size=-round(size * self._scale_factor), weight="bold" if weight == "bold" else "normal"
        )

    def _flat(self, points: Iterable[Point]) -> list[float]:
        return [value * self._scale_factor for point in points for value in point]

    def _box(self, left: float, top: float, right: float, bottom: float, radius: float, fill: str) -> None:
        corners = (
            (right - radius, top + radius, -90),
            (right - radius, bottom - radius, 0),
            (left + radius, bottom - radius, 90),
            (left + radius, top + radius, 180),
        )
        points = [
            (cx + radius * math.cos(math.radians(start + step * 9)), cy + radius * math.sin(math.radians(start + step * 9)))
            for cx, cy, start in corners
            for step in range(11)
        ]
        self.create_polygon(*self._flat(points), fill=fill, outline="", tags="lock")
