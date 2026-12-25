import json
import os
import sys
from pathlib import Path

from encryption_tool.i18n import Language
from encryption_tool.utils.logger import get_logger

logger = get_logger(__name__)


def default_settings_path() -> Path:
    """OS ごとの、ユーザー設定の置き場所"""
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    elif sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "python-encryption-tool" / "settings.json"


class SettingsService:
    """次回の起動に引き継ぐ設定。保存するのは画面の言語だけで、パスワードやファイル名は書かない。"""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path or default_settings_path()

    def load_language(self) -> Language:
        """保存がない、または読めないときは日本語にする"""
        try:
            return Language[json.loads(self._path.read_text(encoding="utf-8"))["language"].upper()]
        except FileNotFoundError:
            return Language.JA
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            logger.warning("設定を読み込めないため、日本語で起動します: %r", error)
            return Language.JA

    def save_language(self, language: Language) -> None:
        """保存できなくても、画面の切り替えは続ける"""
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(json.dumps({"language": language.name.lower()}) + "\n", encoding="utf-8")
        except OSError as error:
            logger.warning("設定を保存できませんでした: %s", error)
