import pytest

from encryption_tool.models.encrypted_header import MAX_ITERATIONS, EncryptedHeader

HEADER = EncryptedHeader(salt=b"s" * 32, iterations=600_000)


def test_header_round_trip() -> None:
    assert EncryptedHeader.split(HEADER.to_bytes() + b"token") == (HEADER, b"token")


def test_legacy_token_has_no_header() -> None:
    assert EncryptedHeader.split(b"gAAAAABtoken") == (None, b"gAAAAABtoken")


@pytest.mark.parametrize(
    "blob",
    [
        b"",
        b"plain text",
        b"PETENC",  # 途中で切れている
        HEADER.to_bytes(),  # 中身がない
        b"PETENC\x09" + HEADER.to_bytes()[7:] + b"token",  # 知らない版
        EncryptedHeader(salt=b"s" * 32, iterations=MAX_ITERATIONS + 1).to_bytes() + b"token",
        EncryptedHeader(salt=b"s" * 32, iterations=0).to_bytes() + b"token",
        EncryptedHeader(salt=b"", iterations=10).to_bytes() + b"token",
    ],
)
def test_broken_or_foreign_data_is_rejected(blob: bytes) -> None:
    with pytest.raises(ValueError):
        EncryptedHeader.split(blob)
