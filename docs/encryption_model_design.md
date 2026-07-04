# クラス設計・モデル設計

## EncryptionResult (`src/encryption_tool/models/result.py`)

**役割：** 暗号化・復号の処理結果を表すエンティティ
**責務：**

* 処理の成否（`success`）、処理後のバイトデータ（`data`）、エラーメッセージ（`error_message`）を不変（Immutable）データとして保持する。
* インスタンス化の直後に、成功/失敗時のデータの整合性を検証する（`__post_init__`）。
**使用技術：**
* `dataclass (frozen=True)`、型ヒント（`bytes | None`）

---

## CipherService (`src/encryption_tool/services/cipher_service.py`)

**役割：** 暗号化・復号のコアロジックの実行
**責務：**

* `cryptography.fernet.Fernet` を用いた、テキストおよびバイトデータの暗号化・復号。
* 新規の安全な共通鍵（Fernetキー）の生成。
* 暗号化・復号失敗時の例外（InvalidTokenなど）をキャッチし、`EncryptionResult` に安全に変換する。
**使用技術：**
* `cryptography`

---

## FileRepository (`src/encryption_tool/utils/file_repository.py`)

**役割：** ファイルシステムとの仲介（永続化・ファイル操作）
**責務：**

* `pathlib.Path` を用いた、安全なファイルの読み込みおよび書き込み。
* 暗号化対象ファイルの読み込み、暗号化済みファイルの別名保存。
* 生成した共通鍵（`.key` ファイル）の安全な保存・読み込み。
**使用技術：**
* `pathlib`

---

## EncryptionApp (`src/encryption_tool/main.py`)

**役割：** アプリケーション全体の中央制御（DI・責務分離）
**責務：**

* 各種サービス（`CipherService`, `FileRepository`）のインスタンスを管理し、相互に依存性を注入（DI）する。
* GUIからのイベント（ボタン押下など）を受け取り、ビジネスロジックを実行してUI側に結果（`EncryptionResult`）を返す。

---

## EncryptionGui (`src/encryption_tool/gui/main_window.py`)

**役割：** ユーザーインターフェース（画面描画）
**責務：**

* `CustomTkinter` を用いたモダンなウィンドウ、パスワード欄、ファイル選択ボタン、実行ボタン、結果表示エリアの描画。
* ユーザーからの入力値（ファイルパスやテキスト）のバリデーション（空チェック等）。
* 処理結果に応じたメッセージ表示、およびエラー発生時のダイアログ表示。
**使用技術：**
* `CustomTkinter`
