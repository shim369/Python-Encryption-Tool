"""アニメーションの進み具合（0〜1）から、鍵と錠の状態を計算する。画面には依存しない。"""

import math
from dataclasses import dataclass

DURATION_MS = 3800
REFUSAL_MS = 2200

# 進み具合の区切り。暗号化は 0 → 1、復号は 1 → 0 に進む
INSERTED = 0.20
TURNED = 0.40
SHUT = 0.46
SCRAMBLED = 0.84


def clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def ease(value: float) -> float:
    return value * value * (3 - 2 * value)


@dataclass(frozen=True)
class Pose:
    slide: float  # 鍵の差し込み具合
    shake: float  # 引っかかったときの横揺れ
    turn: float  # 鍵の回転（縦方向の縮み。-1〜1）
    shackle: float  # つるの閉まり具合
    scramble: float  # 暗号文に変わった割合
    clunk: float  # 閉まった瞬間の沈み込み


def pose_at(progress: float, refusal: float | None = None) -> Pose:
    """refusal は、違うパスワードで開けようとしたときの動きの進み具合"""
    slide = ease(clamp(progress / INSERTED)) * (1 - ease(clamp((progress - SCRAMBLED) / (1 - SCRAMBLED))))
    shake = 0.0
    if refusal is not None:
        slide = ease(clamp(refusal / 0.3)) * (1 - ease(clamp((refusal - 0.7) / 0.3)))
        if 0.32 < refusal < 0.68:
            shake = math.sin(refusal * 95) * 5
    return Pose(
        slide=slide,
        shake=shake,
        turn=math.cos(2 * math.pi * ease(clamp((progress - 0.22) / 0.18))),
        shackle=ease(clamp((progress - TURNED) / 0.07)),
        scramble=clamp((progress - 0.48) / 0.32),
        clunk=6 * math.sin(math.pi * clamp((progress - 0.45) / 0.05)),
    )


def step_label(progress: float, locking: bool) -> str:
    """動いている間に出す見出し"""
    if progress < INSERTED:
        return "鍵を差し込んでいます" if locking else "鍵を抜いています"
    if progress < TURNED:
        return "鍵を回しています"
    if progress < SCRAMBLED:
        return "文字を暗号に変えています" if locking else "文字を元に戻しています"
    return "鍵を抜いています" if locking else "鍵を差し込んでいます"
