import base64
from pathlib import Path

import pytest

from encryption_tool.services.crypto_hasher import DEFAULT_KDF_ITERATIONS, CryptoHasher

SALT = b"0123456789abcdef0123456789abcdef"


@pytest.fixture
def hasher() -> CryptoHasher:
    return CryptoHasher({"length": 32, "iterations": 10, "kdf_iterations": 10})


def test_generate_salt_is_random_and_has_configured_length(hasher: CryptoHasher) -> None:
    first, second = hasher.generate_salt(), hasher.generate_salt()
    assert len(first) == 32
    assert first != second


def test_default_kdf_iterations() -> None:
    assert CryptoHasher.create_default().kdf_iterations == DEFAULT_KDF_ITERATIONS == 600_000


def test_derive_key_is_a_fernet_key_and_reproducible(hasher: CryptoHasher) -> None:
    key = hasher.derive_key("password", SALT)
    assert len(base64.urlsafe_b64decode(key)) == 32
    assert key == hasher.derive_key("password", SALT)


def test_derive_key_depends_on_password_salt_and_iterations(hasher: CryptoHasher) -> None:
    key = hasher.derive_key("password", SALT)
    assert key != hasher.derive_key("Password", SALT)
    assert key != hasher.derive_key("password", SALT[::-1])
    assert key != hasher.derive_key("password", SALT, iterations=11)


def test_derive_key_does_not_ignore_characters_after_32(hasher: CryptoHasher) -> None:
    """旧バージョンでは33文字目以降が無視されていた"""
    assert hasher.derive_key("a" * 32 + "x", SALT) != hasher.derive_key("a" * 32 + "y", SALT)


def test_derive_key_treats_composed_and_decomposed_japanese_as_same(hasher: CryptoHasher) -> None:
    """「が」は1文字でも「か」+濁点でも同じ鍵になる"""
    assert hasher.derive_key("\u304c", SALT) == hasher.derive_key("\u304b\u3099", SALT)


def test_stretch_password_returns_64_hex_characters(hasher: CryptoHasher) -> None:
    digest = hasher.stretch_password("password", SALT)
    assert len(digest) == 64
    int(digest, 16)


def test_save_salt_file_creates_parent_directories(hasher: CryptoHasher, tmp_path: Path) -> None:
    target = tmp_path / "a" / "b" / "salt.bin"
    hasher.save_salt_file(target, SALT)
    assert target.read_bytes() == SALT
