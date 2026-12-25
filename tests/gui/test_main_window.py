"""画面を実際に立ち上げて、操作の流れを確かめる。ディスプレイがない環境では飛ばす。"""

import time
import tkinter as tk
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from encryption_tool.gui import motion
from encryption_tool.gui.main_window import EncryptionGui


@pytest.fixture
def app(monkeypatch: pytest.MonkeyPatch) -> Iterator[EncryptionGui]:
    monkeypatch.setattr(motion, "DURATION_MS", 200)
    monkeypatch.setattr(motion, "REFUSAL_MS", 200)
    try:
        window = EncryptionGui()
    except tk.TclError:
        pytest.skip("ディスプレイがありません")
    yield window
    window.destroy()


def wait(app: EncryptionGui, ready: Callable[[], bool]) -> None:
    limit = time.monotonic() + 20
    while not ready():
        assert time.monotonic() < limit, "時間内に終わりませんでした"
        app.update()
        time.sleep(0.005)


def press(app: EncryptionGui, button: str, password: str) -> str:
    app.password_entry.delete(0, "end")
    app.password_entry.insert(0, password)
    getattr(app, button).invoke()
    wait(app, lambda: not app._busy)
    return app.scene._texts["heading"]


def test_encrypt_refuse_and_decrypt(app: EncryptionGui, tmp_path: Path) -> None:
    source = tmp_path / "a.txt"
    source.write_text("secret")
    app.open_target(source)

    assert press(app, "encrypt_button", "") == "パスワードが空です"
    assert press(app, "encrypt_button", "right") == "鍵がないと読めません"
    assert app._target == tmp_path / "a.txt.enc"
    source.unlink()

    assert press(app, "decrypt_button", "wrong") == "この鍵では開きません"
    assert not source.exists()

    assert press(app, "decrypt_button", "right") == "まだ誰でも読めます"
    assert source.read_text() == "secret"


def test_folder_round_trip(app: EncryptionGui, tmp_path: Path) -> None:
    folder = tmp_path / "資料"
    folder.mkdir()
    for name in ("a.txt", "b.txt", "c.txt"):
        (folder / name).write_text(name)
    app.open_target(folder)

    press(app, "encrypt_button", "pw")
    assert len(list(folder.glob("*.enc"))) == 3
    for path in folder.glob("*.txt"):
        path.unlink()
    press(app, "decrypt_button", "pw")
    assert sorted(path.name for path in folder.glob("*.txt")) == ["a.txt", "b.txt", "c.txt"]


def test_refused_mixed_folder_returns_to_open_lock(app: EncryptionGui, tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("a")
    app.file_service.encrypt_path(tmp_path, "right")
    app.open_target(tmp_path)
    assert press(app, "decrypt_button", "wrong") == "この鍵では開きません"
    assert app._progress == 0.0


def test_file_that_cannot_be_decrypted(app: EncryptionGui, tmp_path: Path) -> None:
    path = tmp_path / "plain.txt"
    path.write_text("plain")
    app.open_target(path)
    assert press(app, "decrypt_button", "pw") == "復号できませんでした"


def test_file_removed_before_encryption(app: EncryptionGui, tmp_path: Path) -> None:
    path = tmp_path / "gone.txt"
    path.write_text("x")
    app.open_target(path)
    path.unlink()
    assert press(app, "encrypt_button", "pw") == "暗号化できませんでした"
    assert app._progress == 0.0
