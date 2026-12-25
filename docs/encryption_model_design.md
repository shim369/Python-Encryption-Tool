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

## EncryptedHeader (`src/encryption_tool/models/encrypted_header.py`)

**役割：** `.enc` の先頭に置く、鍵を作り直すための情報

| 項目 | バイト数 | 内容 |
| --- | --- | --- |
| 識別子 | 6 | `PETENC` |
| 形式の版 | 1 | `2` |
| 反復回数 | 4 | PBKDF2 の反復回数（ビッグエンディアン） |
| ソルト長 | 1 | `32` |
| ソルト | 32 | 操作ごとに作る乱数 |
| トークン | 残り | Fernet トークン |

先頭が `gAAAA` のファイルは、ヘッダーのない v0.1.0 の形式として扱う。

---

## CryptoHasher (`src/encryption_tool/services/crypto_hasher.py`)

**役割：** ソルトの生成と、パスワードからの鍵の導出（PBKDF2-HMAC-SHA256、60万回）

---

## FileService (`src/encryption_tool/services/file_service.py`)

**役割：** ファイルとフォルダの暗号化・復号
**責務：**

* 1回の操作につきソルトを1つ作り、フォルダ内の全ファイルで鍵を共有する。
* 1件失敗しても残りを続け、結果を `BatchReport` にまとめる。
* 既存のファイルを上書きしない。

---

## EncryptionGui (`src/encryption_tool/gui/main_window.py`)

**役割：** 操作の受け付けと画面の進行
**責務：**

* 暗号化と復号を別スレッドで実行し、結果をキューで受け取る。画面の部品にはメインスレッドからだけ触る。
* 暗号化は、処理が終わるまで鍵を回したところで待つ。復号は、鍵が合うと分かってから動かす。
* 描画は `LockScene`、動きの計算は `motion`、鍵の形は `key_shape` に任せる。

---

## i18n (`src/encryption_tool/i18n.py`)

**役割：** 画面の文言の日本語・英語切り替え
**責務：**

* 日本語の原文をキーにして英訳を引く。訳のない文言（OS のエラーなど）は原文のまま出す。
* `Text` が原文と埋め込む値を持つので、表示中の文言も切り替えと同時に出し直せる。

---

## SettingsService (`src/encryption_tool/services/settings_service.py`)

**役割：** 選んだ言語を次回の起動に引き継ぐ
**責務：**

* OS ごとのユーザー設定フォルダに、言語だけを JSON で保存する。
* 設定がない、または壊れているときは日本語にする。保存に失敗しても画面の操作は止めない。
