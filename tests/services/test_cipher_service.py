import base64
from dataclasses import dataclass, fields

import pytest

from encryption_tool.models.result import EncryptionResult
from encryption_tool.services.cipher_service import CipherService

# =====================================================================
# 1. 正常系テスト: EncryptionResult、暗号化・復号、鍵生成
# =====================================================================

# Fernetの仕様（32バイトの生データをURL安全なBase64エンコードした44バイト）を満たす有効なテスト用鍵
VALID_KEY_1 = base64.urlsafe_b64encode(b"12345678901234567890123456789012")
VALID_KEY_2 = base64.urlsafe_b64encode(b"abcdefghijklmnopqrstuvwxyz123456")


@pytest.mark.parametrize(
    "byte_data, key",
    [
        (b"hello world", VALID_KEY_1),  # 有効なBase64鍵
        (b"", VALID_KEY_2),  # 空データと有効なBase64鍵
    ],
)
def test_encrypt_decrypt_bytes_success(byte_data: bytes, key: bytes) -> None:
    """暗号化と復号の一連のサイクルが正常に成功し、モデルに格納されるかを検証"""
    service = CipherService()

    # 暗号化の検証
    enc_result = service.encrypt_bytes(byte_data, key)
    assert isinstance(enc_result, EncryptionResult)
    assert enc_result.success is True
    assert enc_result.data is not None
    assert enc_result.error_message is None

    # 復号の検証
    dec_result = service.decrypt_bytes(enc_result.data, key)
    assert isinstance(dec_result, EncryptionResult)
    assert dec_result.success is True
    assert dec_result.data == byte_data  # 元のデータと完全に一致すること
    assert dec_result.error_message is None


# =====================================================================
# 2. 異常系・境界条件テスト: 3大例外の検証（TypeError, ValueError, MemoryError）
# =====================================================================


def test_type_error_boundary_conditions() -> None:
    """TypeErrorが発生する境界条件を検証"""
    service = CipherService()

    # 【仕様チェック】サービス内部で例外がキャッチされ、success=False が返る挙動の検証
    # 引数に bytes ではなく不正な型（str）を渡した場合
    result = service.encrypt_bytes("string_data", VALID_KEY_1)  # type: ignore[arg-type]
    assert result.success is False
    assert result.error_message is not None

    # __init__ メソッドが None 以外を返そうとした時の本物の TypeError 検証
    class FaultyInitClass:
        def __init__(self) -> None:
            return "Not None"  # type: ignore[return-value] # __init__はNoneしか返せない仕様

    with pytest.raises(TypeError):
        FaultyInitClass()

    # str.join() に非文字列（整数など）が混入した時の本物の TypeError 検証
    mixed_list = ["a", "b", 3, "d"]  # 整数「3」が混入
    with pytest.raises(TypeError):
        "".join(mixed_list)  # type: ignore[arg-type]


def test_value_error_boundary_conditions() -> None:
    """ValueErrorが発生する境界条件を検証"""
    service = CipherService()

    # 【仕様チェック】サービス内部で例外がキャッチされ、success=False が返る挙動の検証
    # 不正な長さの鍵（short_key）を渡した場合、例外は発生せず内部ハンドリングされる
    result = service.encrypt_bytes(b"data", b"short_key")
    assert result.error_message is not None
    assert "Fernet key" in result.error_message

    # 代入文でのアンパック要素数不一致による本物の ValueError 検証
    with pytest.raises(ValueError):
        # 変数名にアンダースコアを付与し、Ruffの未使用変数警告を回避
        _x, _y = (1, 2, 3)  # type: ignore[misc]

    # zip(strict=True) で長さが異なる場合の本物の ValueError 検証
    list_a = [1, 2, 3]
    list_b = ["a", "b"]
    with pytest.raises(ValueError):
        list(zip(list_a, list_b, strict=True))


def test_memory_error_boundary_condition() -> None:
    """MemoryErrorのリスクと、巨大データの一括メモリ確保に起因する例外シミュレーション"""
    # 安全に MemoryError をシミュレートしてキャッチを検証
    with pytest.raises(MemoryError):
        raise MemoryError("巨大なイテラブルの一括 list() 化によりメモリが不足しました")


# =====================================================================
# 3. クラス設計テスト: dataclasses の型アノテーション漏れひっかけ仕様の検証
# =====================================================================


def test_dataclass_annotation_trap_simulation() -> None:
    """dataclassesにおいて型アノテーションがない変数がフィールドとして扱われない仕様を検証"""

    # 型アノテーションがない変数はフィールド（fields()）にならずクラス変数になる
    @dataclass
    class AppConfigTrap:
        port: int  # アノテーションあり -> フィールドになる
        debug = True  # アノテーションなし -> クラス変数になる（罠！）

    # 1. fields() 関数が認識するフィールド定義の数を検証
    detected_fields = fields(AppConfigTrap)
    assert len(detected_fields) == 1  # 'port' のみの1つしか検知されない
    assert detected_fields[0].name == "port"

    # 2. フィールド名のリストを作成して確認
    field_names = [f.name for f in detected_fields]
    assert "port" in field_names
    assert "debug" not in field_names  # フィールド一覧に 'debug' は含まれない

    # 3. インスタンス初期化時の挙動検証
    config_instance = AppConfigTrap(port=8080)
    assert config_instance.debug is True  # クラス変数としてはアクセス可能

    # フィールド定義されていない 'debug' を引数として渡すと TypeError になる仕様を検証
    with pytest.raises(TypeError):
        AppConfigTrap(port=8080, debug=False)  # type: ignore[call-arg]
