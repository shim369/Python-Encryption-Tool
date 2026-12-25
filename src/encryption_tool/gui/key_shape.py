"""パスワードから鍵の形を決め、鍵の山がピンを持ち上げる高さを求める。"""

import hashlib
import hmac

TEETH = 9
TOOTH_WIDTH = 26
FIRST_TOOTH = 143  # 鍵の左端から最初の歯の中心まで
TIP = 378  # 鍵の左端から先端まで
REST = 3.0  # 鍵がないときのピンの高さ
_FLAT = 6  # 歯の平らな部分の半分の幅


def cut_key(password: str, secret: bytes) -> tuple[float, ...]:
    """歯の高さを9本分返す。

    secret は起動のたびに作る乱数。画面の写真や録画から鍵の形を読み取られても、
    パスワードの候補を絞り込む手がかりにならない。
    """
    if not password:
        return (REST,) * TEETH
    digest = hmac.new(secret, password.encode("utf-8"), hashlib.sha256).digest()
    return tuple(4 + byte % 5 * 4.5 for byte in digest[:TEETH])


def ridge(teeth: tuple[float, ...], x: float) -> float:
    """鍵の左端から x の位置にある山の高さ"""
    last = FIRST_TOOTH + TOOTH_WIDTH * (TEETH - 1) + _FLAT
    if x > TIP:
        return REST
    if x > last:
        return teeth[-1] + (REST - teeth[-1]) * (x - last) / (TIP - last)
    if x <= FIRST_TOOTH:
        return teeth[0]
    index = min(TEETH - 2, int((x - FIRST_TOOTH) // TOOTH_WIDTH))
    offset = x - FIRST_TOOTH - index * TOOTH_WIDTH
    blend = max(0.0, min(1.0, (offset - _FLAT) / (TOOTH_WIDTH - 2 * _FLAT)))
    return teeth[index] + (teeth[index + 1] - teeth[index]) * blend


def blade_outline(teeth: tuple[float, ...]) -> list[tuple[float, float]]:
    """鍵の刃の輪郭。原点は鍵の左端、縦は回転の軸"""
    points: list[tuple[float, float]] = [(98, -9), (130, -9)]
    for index, height in enumerate(teeth):
        center = FIRST_TOOTH + TOOTH_WIDTH * index
        points += [(center - _FLAT, 2 - height), (center + _FLAT, 2 - height)]
    return [*points, (TIP, 0), (TIP, 6), (TIP - 10, 16), (98, 16)]
