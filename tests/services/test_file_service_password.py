"""実際の暗号化を通した、パスワードによる暗号化と復号の検証"""

import base64
from pathlib import Path

import pytest
from cryptography.fernet import Fernet

from encryption_tool.models.encrypted_header import EncryptedHeader
from encryption_tool.services.cipher_service import CipherService
from encryption_tool.services.crypto_hasher import CryptoHasher
from encryption_tool.services.file_service import FileService


@pytest.fixture
def service() -> FileService:
    # 反復回数を減らしてテストを速くする
    return FileService(CipherService(CryptoHasher({"length": 32, "kdf_iterations": 10})))


def make(path: Path, data: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


@pytest.mark.parametrize("password", ["password", "a", "日本語のパスワード", "x" * 100])
@pytest.mark.parametrize("data", [b"hello", b"", bytes(range(256))])
def test_file_round_trip(service: FileService, tmp_path: Path, password: str, data: bytes) -> None:
    source = make(tmp_path / "名簿.csv", data)
    encrypted = service.encrypt_path(source, password).succeeded[0].output
    assert encrypted == tmp_path / "名簿.csv.enc"
    assert source.read_bytes() == data  # 元のファイルは残る
    source.unlink()

    report = service.decrypt_path(encrypted, password)
    assert [outcome.output for outcome in report.outcomes] == [source]
    assert source.read_bytes() == data


def test_wrong_password_writes_nothing(service: FileService, tmp_path: Path) -> None:
    source = make(tmp_path / "a.txt", b"secret")
    service.encrypt_path(source, "right")
    source.unlink()

    report = service.decrypt_path(tmp_path / "a.txt.enc", "wrong")
    assert report.is_wrong_key
    assert not source.exists()


def test_same_password_gives_different_salt_each_time(service: FileService, tmp_path: Path) -> None:
    source = make(tmp_path / "a.txt", b"secret")
    first = service.encrypt_path(source, "pw").succeeded[0].output
    second = service.encrypt_path(source, "pw").succeeded[0].output
    assert first is not None and second is not None
    assert EncryptedHeader.split(first.read_bytes())[0] != EncryptedHeader.split(second.read_bytes())[0]


def test_existing_files_are_never_overwritten(service: FileService, tmp_path: Path) -> None:
    source = make(tmp_path / "a.txt", b"old")
    service.encrypt_path(source, "pw")
    source.write_bytes(b"new")

    assert service.encrypt_path(source, "pw").succeeded[0].output == tmp_path / "a (1).txt.enc"
    assert service.decrypt_path(tmp_path / "a.txt.enc", "pw").succeeded[0].output == tmp_path / "a (1).txt"
    assert source.read_bytes() == b"new"
    assert (tmp_path / "a (1).txt").read_bytes() == b"old"


def test_folder_handles_every_file_including_subfolders(service: FileService, tmp_path: Path) -> None:
    files = {tmp_path / name: name.encode() for name in ("a.txt", "b.txt", "sub/c.txt", "sub/deep/d.txt")}
    for path, data in files.items():
        make(path, data)
    progress: list[tuple[int, int]] = []

    report = service.encrypt_path(tmp_path, "pw", lambda done, total: progress.append((done, total)))
    assert len(report.succeeded) == 4
    assert progress == [(1, 4), (2, 4), (3, 4), (4, 4)]

    for path in files:
        path.unlink()
    assert len(service.decrypt_path(tmp_path, "pw").succeeded) == 4
    assert {path: path.read_bytes() for path in files} == files


def test_folder_does_not_encrypt_encrypted_files_again(service: FileService, tmp_path: Path) -> None:
    make(tmp_path / "a.txt", b"a")
    service.encrypt_path(tmp_path, "pw")
    service.encrypt_path(tmp_path, "pw")
    assert not list(tmp_path.glob("*.enc.enc"))


def test_folder_continues_after_a_broken_file(service: FileService, tmp_path: Path) -> None:
    make(tmp_path / "b.txt", b"b")
    service.encrypt_path(tmp_path, "pw")
    make(tmp_path / "a.enc", b"not encrypted")

    report = service.decrypt_path(tmp_path, "pw")
    assert [outcome.source.name for outcome in report.failed] == ["a.enc"]
    assert [outcome.source.name for outcome in report.succeeded] == ["b.txt.enc"]
    assert not report.is_wrong_key


def test_plain_file_is_not_reported_as_wrong_password(service: FileService, tmp_path: Path) -> None:
    report = service.decrypt_path(make(tmp_path / "a.txt", b"plain"), "pw")
    assert not report.succeeded
    assert not report.is_wrong_key


def test_missing_file_is_reported(service: FileService, tmp_path: Path) -> None:
    assert service.encrypt_path(tmp_path / "none.txt", "pw").failed[0].error


def test_legacy_file_can_still_be_decrypted(service: FileService, tmp_path: Path) -> None:
    """v0.1.0 で作った .enc（パスワードを空白で32文字に埋めた鍵）を復号できる"""
    legacy_key = base64.urlsafe_b64encode("himitsu".ljust(32)[:32].encode("utf-8"))
    encrypted = make(tmp_path / "old.txt.enc", Fernet(legacy_key).encrypt(b"legacy"))

    assert service.decrypt_path(encrypted, "wrong").is_wrong_key
    assert service.decrypt_path(encrypted, "日本語").is_wrong_key
    assert service.decrypt_path(encrypted, "himitsu").succeeded[0].output == tmp_path / "old.txt"
    assert (tmp_path / "old.txt").read_bytes() == b"legacy"
