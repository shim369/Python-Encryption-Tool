import ast
import re
from pathlib import Path

import pytest

import encryption_tool
from encryption_tool.i18n import ENGLISH, Language, Text, verbatim

PACKAGE = Path(encryption_tool.__file__).parent
JAPANESE = re.compile(r"[ぁ-んァ-ヶ一-龠]")
# 画面に出る文言を持つファイル
SCREEN_FILES = (
    "gui/main_window.py",
    "gui/lock_scene.py",
    "gui/motion.py",
    "models/encrypted_header.py",
    "services/preview_service.py",
)


def screen_strings(path: Path) -> set[str]:
    """docstring とログを除いた、日本語の文字列リテラル"""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    skipped: set[int] = set()
    for node in ast.walk(tree):
        is_log = isinstance(node, ast.Call) and ast.unparse(node.func).startswith("logger.")
        if is_log or (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)):
            skipped.update(id(child) for child in ast.walk(node))
    return {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and id(node) not in skipped
        and JAPANESE.search(node.value)
    }


@pytest.mark.parametrize("name", SCREEN_FILES)
def test_every_screen_string_has_a_translation(name: str) -> None:
    strings = screen_strings(PACKAGE / name)
    assert strings
    assert strings <= ENGLISH.keys()


def test_translations_keep_the_same_placeholders() -> None:
    def fields(text: str) -> list[str]:
        return sorted(re.findall(r"\{\w+\}", text))

    for source, english in ENGLISH.items():
        assert fields(source) == fields(english), source
        assert not JAPANESE.search(english), source


def test_text_renders_in_either_language() -> None:
    text = Text("{count}件を暗号化しました", count=3)
    assert text.render(Language.JA) == "3件を暗号化しました"
    assert text.render(Language.EN) == "Files encrypted: 3"


def test_unknown_and_verbatim_text_is_left_alone() -> None:
    assert Text("disk {full}").render(Language.EN) == "disk {full}"
    assert verbatim("ファイル").render(Language.EN) == "ファイル"
