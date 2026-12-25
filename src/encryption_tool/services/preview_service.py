from itertools import islice
from pathlib import Path

from encryption_tool.i18n import Language, Text
from encryption_tool.models.encrypted_header import EncryptedHeader
from encryption_tool.models.preview import Preview
from encryption_tool.services.file_service import FileService, is_encrypted_name

COLUMNS = 16
ROWS = 4
_HEAD_BYTES = 4096
_MAX_COUNT = 1000


def fit(text: str, width: int = COLUMNS) -> str:
    """表示できない文字を空白に置き換え、長すぎる行は「…」で終える"""
    clean = "".join(char if char.isprintable() else " " for char in text).rstrip()
    return clean if len(clean) <= width else f"{clean[: width - 1]}…"


def format_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB"):
        if value < 1024:
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GB"


class PreviewService:
    """選んだファイルの冒頭を、錠の窓に出せる形に整える。読むのは先頭の数KBだけ。"""

    def __init__(self, file_service: FileService) -> None:
        self._file_service = file_service

    def build(self, target: Path, language: Language = Language.JA) -> Preview:
        if target.is_dir():
            return self._folder(target, language)
        locked = is_encrypted_name(target)
        with target.open("rb") as file:
            head = file.read(_HEAD_BYTES)
        if locked:
            return Preview(self.cipher_lines(head), locked=True)
        return Preview(self._plain_lines(target, head, language), locked=False)

    @staticmethod
    def cipher_lines(blob: bytes) -> tuple[str, ...]:
        """暗号文の先頭64文字を16文字ずつに分ける"""
        try:
            _header, token = EncryptedHeader.split(blob)
        except ValueError:
            token = b"?" * (COLUMNS * ROWS)
        text = token[: COLUMNS * ROWS].decode("ascii", errors="replace").ljust(COLUMNS * ROWS, "=")
        return tuple(text[row * COLUMNS : (row + 1) * COLUMNS] for row in range(ROWS))

    def _folder(self, target: Path, language: Language) -> Preview:
        files = list(islice(self._file_service.scan_dir(target), _MAX_COUNT))
        encrypted = [path for path in files if is_encrypted_name(path)]
        if files and len(encrypted) == len(files):
            with encrypted[0].open("rb") as file:
                return Preview(self.cipher_lines(file.read(_HEAD_BYTES)), locked=True)
        names = [path.name for path in sorted(files) if not is_encrypted_name(path)]
        if len(files) == _MAX_COUNT:
            count = Text("{count}件以上", count=len(files))
        else:
            count = Text("{count}件のファイル", count=len(names))
        return Preview(self._pad([target.name, count.render(language), *names]), locked=False)

    def _plain_lines(self, target: Path, head: bytes, language: Language) -> tuple[str, ...]:
        text = self._decode(head)
        if text is None:
            kind = target.suffix.removeprefix(".").upper()
            label = Text("{kind}ファイル", kind=kind) if kind else Text("ファイル")
            return self._pad([target.name, label.render(language), format_size(target.stat().st_size)])
        body = [line for line in text.splitlines() if line.strip()]
        return self._pad([target.name, *(body or [Text("（空のファイル）").render(language)])])

    @staticmethod
    def _decode(head: bytes) -> str | None:
        """文字として読めなければ None"""
        if b"\0" in head:
            return None
        for encoding in ("utf-8-sig", "cp932"):
            # 読み取った末尾で文字が途切れていることがあるので、最大3バイトまで削って試す
            for cut in range(4 if len(head) == _HEAD_BYTES else 1):
                try:
                    return head[: len(head) - cut].decode(encoding)
                except UnicodeDecodeError:
                    continue
        return None

    @staticmethod
    def _pad(lines: list[str]) -> tuple[str, ...]:
        return tuple(fit(line) for line in (lines + [""] * ROWS)[:ROWS])
