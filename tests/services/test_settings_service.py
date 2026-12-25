from pathlib import Path

import pytest

from encryption_tool.i18n import Language
from encryption_tool.services.settings_service import SettingsService


def test_starts_in_japanese_without_a_saved_setting(tmp_path: Path) -> None:
    assert SettingsService(tmp_path / "settings.json").load_language() is Language.JA


@pytest.mark.parametrize("language", list(Language))
def test_language_round_trip(tmp_path: Path, language: Language) -> None:
    path = tmp_path / "new folder" / "settings.json"
    SettingsService(path).save_language(language)
    assert SettingsService(path).load_language() is language


@pytest.mark.parametrize("content", [b"", b"{", b"[]", b"{}", b'{"language": 1}', b'{"language": "fr"}', b"\xff\xfe"])
def test_broken_setting_falls_back_to_japanese(tmp_path: Path, content: bytes) -> None:
    path = tmp_path / "settings.json"
    path.write_bytes(content)
    assert SettingsService(path).load_language() is Language.JA


def test_failure_to_save_is_ignored(tmp_path: Path) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("x")
    SettingsService(blocker / "settings.json").save_language(Language.EN)
