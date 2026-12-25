"""画面の文言の日本語・英語切り替え。

gettext と同じく、日本語の原文をそのまま訳文を引くキーにする。
モデルやサービスは日本語のメッセージを返すだけでよく、言語を知るのは画面だけになる。
"""

from enum import StrEnum
from typing import Final


class Language(StrEnum):
    """値は切り替えボタンに出す名前"""

    JA = "日本語"
    EN = "English"


ENGLISH: Final[dict[str, str]] = {
    # 見出しと説明
    "ファイルを選んでください": "Choose a file",
    "鍵をかけると、中身が暗号に変わります": "Lock it to turn the contents into ciphertext",
    "まだ誰でも読めます": "Anyone can read this",
    "鍵がないと読めません": "Needs the key to read",
    "パスワードを入れて、鍵を開けてください": "Enter the password to unlock it",
    "読み込めませんでした": "Could not open it",
    "もう鍵がかかっています": "Already locked",
    "別のファイルを選ぶか、鍵を開けてください": "Choose another file, or unlock this one",
    "暗号化したファイルがありません": "No encrypted files",
    "フォルダの中に .enc が見つかりませんでした": "This folder contains no .enc files",
    "鍵を確かめています": "Checking the key",
    "左下のボタンから、ファイルかフォルダを選べます": "Use the buttons at the bottom left",
    "パスワードが空です": "Password is empty",
    "入力すると、鍵の形が決まります": "Your password decides the shape of the key",
    "この鍵では開きません": "This key does not fit",
    "パスワードが違います。入力し直してください": "Wrong password. Please try again",
    "暗号化できませんでした": "Could not encrypt",
    "復号できませんでした": "Could not decrypt",
    "対象のファイルがありません": "There are no files to process",
    # 処理の途中と結果
    "鍵を差し込んでいます": "Inserting the key",
    "鍵を抜いています": "Removing the key",
    "鍵を回しています": "Turning the key",
    "文字を暗号に変えています": "Scrambling the text",
    "文字を元に戻しています": "Restoring the text",
    "{done} / {total} 件": "{done} / {total} files",
    "出力: {name}": "Output: {name}",
    "{count}件を暗号化しました": "Files encrypted: {count}",
    "{count}件を復号しました": "Files decrypted: {count}",
    "（{count}件は失敗。詳しくはログへ）": " (failed: {count}, see the log)",
    "（元のファイルは残っています）": " (original kept)",
    # 部品
    "パスワード（鍵の形が変わります）": "Password (shapes the key)",
    "まだ選んでいません": "Nothing selected",
    "ファイルを選ぶ": "Choose file",
    "フォルダを選ぶ": "Choose folder",
    "鍵を開ける（復号）": "Unlock (decrypt)",
    "鍵をかける（暗号化）": "Lock (encrypt)",
    "施錠中": "Locked",
    "解錠中": "Unlocked",
    # 錠の窓（1行16文字まで）
    "ここにファイルの": "File contents",
    "中身が出ます": "appear here",
    "{count}件のファイル": "Files: {count}",
    "{count}件以上": "Files: {count}+",
    "{kind}ファイル": "{kind} file",
    "ファイル": "File",
    "（空のファイル）": "(empty file)",
    # サービスが返すエラー
    "このツールで暗号化したファイルではありません": "This file was not encrypted by this tool",
    "対応していない形式です": "Unsupported format version",
    "ファイルが壊れています": "The file is damaged",
    "無効な鍵、またはデータが改ざんされています。": "Invalid key, or the data was modified.",
}


class Text:
    """あとから別の言語でも表示し直せる文言。原文と、そこに埋め込む値を持つ"""

    def __init__(self, source: str, **values: object) -> None:
        self._source = source
        self._values = values

    def render(self, language: Language) -> str:
        # 訳のない文言（OS のエラーメッセージなど）は原文のまま出す
        text = ENGLISH.get(self._source, self._source) if language is Language.EN else self._source
        return text.format(**self._values) if self._values else text


def verbatim(value: str) -> Text:
    """ファイル名のように、訳してはいけない文字列"""
    return Text("{value}", value=value)
