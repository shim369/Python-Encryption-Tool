from dataclasses import dataclass


@dataclass(frozen=True)
class Preview:
    """錠の窓に出す中身。lines は1行16文字までの4行。"""

    lines: tuple[str, ...]
    locked: bool
