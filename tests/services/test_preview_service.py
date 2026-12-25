from pathlib import Path

import pytest

from encryption_tool.services.cipher_service import CipherService
from encryption_tool.services.crypto_hasher import CryptoHasher
from encryption_tool.services.file_service import FileService
from encryption_tool.services.preview_service import PreviewService, fit, format_size


@pytest.fixture
def files() -> FileService:
    return FileService(CipherService(CryptoHasher({"length": 32, "kdf_iterations": 10})))


@pytest.fixture
def previews(files: FileService) -> PreviewService:
    return PreviewService(files)


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "cp932"])
def test_text_shows_name_and_first_lines(previews: PreviewService, tmp_path: Path, encoding: str) -> None:
    path = tmp_path / "名簿.csv"
    path.write_text("佐藤\n\n鈴木\n高橋\n田中\n", encoding=encoding)
    preview = previews.build(path)
    assert preview.lines == ("名簿.csv", "佐藤", "鈴木", "高橋")
    assert not preview.locked


def test_text_cut_in_the_middle_of_a_character_is_still_text(previews: PreviewService, tmp_path: Path) -> None:
    path = tmp_path / "long.txt"
    path.write_text("a" + "あ" * 5000, encoding="utf-8")
    assert previews.build(path).lines[1].startswith("aああ")


def test_binary_shows_kind_and_size(previews: PreviewService, tmp_path: Path) -> None:
    path = tmp_path / "photo.png"
    path.write_bytes(b"\x89PNG\0" * 1000)
    assert previews.build(path).lines == ("photo.png", "PNGファイル", "4.9 KB", "")


def test_empty_file(previews: PreviewService, tmp_path: Path) -> None:
    path = tmp_path / "empty.txt"
    path.touch()
    assert previews.build(path).lines[1] == "（空のファイル）"


def test_encrypted_file_shows_real_cipher_text(files: FileService, previews: PreviewService, tmp_path: Path) -> None:
    source = tmp_path / "a.txt"
    source.write_text("secret")
    output = files.encrypt_path(source, "pw").succeeded[0].output
    assert output is not None
    preview = previews.build(output)
    assert preview.locked
    assert "".join(preview.lines).encode() in output.read_bytes()
    assert preview.lines[0].startswith("gAAAA")


def test_folder(files: FileService, previews: PreviewService, tmp_path: Path) -> None:
    folder = tmp_path / "資料"
    folder.mkdir()
    (folder / "a.txt").touch()
    (folder / "b.txt").touch()
    assert previews.build(folder).lines == ("資料", "2件のファイル", "a.txt", "b.txt")

    files.encrypt_path(folder, "pw")
    (folder / "a.txt").unlink()
    (folder / "b.txt").unlink()
    assert previews.build(folder).locked


def test_fit_and_format_size() -> None:
    assert fit("a\tb") == "a b"
    assert fit("x" * 17) == "x" * 15 + "…"
    assert [format_size(size) for size in (0, 1023, 1024, 5 * 1024**2, 3 * 1024**3)] == [
        "0 B",
        "1023 B",
        "1.0 KB",
        "5.0 MB",
        "3.0 GB",
    ]
