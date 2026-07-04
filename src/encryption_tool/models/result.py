from dataclasses import dataclass


@dataclass(frozen=True)
class EncryptionResult:
    """暗号化および復号の処理結果を保持する不変（Immutable）データクラス。

    Ch4(dataclass) および Ch5(型ヒント) の実戦用設計。
    """

    success: bool
    data: bytes | None = None  # Optional[bytes] から変更
    error_message: str | None = None  # Optional[str] から変更

    def __post_init__(self) -> None:
        """インスタンス化直後に整合性をチェックするバリデーション（Ch4応用）"""
        if self.success and self.data is None:
            raise ValueError("処理が成功している場合、'data' の格納は必須です。")
        if not self.success and self.error_message is None:
            raise ValueError("処理が失敗している場合、'error_message' は必須です。")
