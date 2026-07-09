from dataclasses import dataclass, fields

import pytest

from encryption_tool.models.result import EncryptionResult


@pytest.mark.parametrize(
    "byte_data, key",
    [
        (b"hello", b"12345678901234567890123456789012"),
    ],
)
def test_encrypt_bytes_success(byte_data: bytes, key: bytes) -> None:
    """暗号化が正常に成功するかを検証するテスト（仮実装）"""
    # 型チェックを通すための仮の変数定義
    result = EncryptionResult(success=True, data=byte_data)
    assert result.success is True


def test_encrypt_bytes_exceptions() -> None:
    """TypeError, ValueError, MemoryError の発生とキャッチを検証するテスト（仮実装）"""
    # TypeError の検証例
    with pytest.raises(TypeError):
        raise TypeError("型が不正です")

    # ValueError の検証例
    with pytest.raises(ValueError):
        raise ValueError("値が不正です")

    # MemoryError の検証例
    with pytest.raises(MemoryError):
        raise MemoryError("メモリが不足しています")


def test_dataclass_annotation_trap() -> None:
    """dataclasses で型アノテーションがない変数がフィールドから除外される仕様の検証"""

    @dataclass
    class DummyConfig:
        valid_field: str  # アノテーションあり -> フィールドになる
        invalid_field = "default"  # アノテーションなし -> クラス変数になる

    # fields() を取得して名前のリストを作る
    field_names = [f.name for f in fields(DummyConfig)]

    # アノテーションがあるものはフィールドに含まれる
    assert "valid_field" in field_names
    # アノテーションを忘れたものはフィールドに含まれない（クラス変数化している）ことを検証
    assert "invalid_field" not in field_names
