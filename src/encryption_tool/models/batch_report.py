from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class FileOutcome:
    """1ファイル分の処理結果。成功なら output、失敗なら error が入る。"""

    source: Path
    output: Path | None = None
    error: str | None = None
    wrong_key: bool = False


@dataclass
class BatchReport:
    """1回の操作（ファイル1件またはフォルダ1つ）の処理結果。"""

    outcomes: list[FileOutcome] = field(default_factory=list)

    @property
    def succeeded(self) -> list[FileOutcome]:
        return [outcome for outcome in self.outcomes if outcome.output is not None]

    @property
    def failed(self) -> list[FileOutcome]:
        return [outcome for outcome in self.outcomes if outcome.output is None]

    @property
    def is_wrong_key(self) -> bool:
        """1件も成功せず、鍵が合わなかったファイルがあるか"""
        return not self.succeeded and any(outcome.wrong_key for outcome in self.outcomes)
