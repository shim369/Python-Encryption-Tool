# Python Encryption Tool

[English](README.md) | 日本語

ファイルとフォルダを、パスワードで暗号化・復号するデスクトップアプリです。
パスワードが鍵の形になり、鍵をかけると中身が暗号に変わる様子を、鍵と錠のアニメーションで見せます。

<img src="docs/images/demo-ja.gif" width="720" alt="顧客名簿に鍵をかけ、違うパスワードでは開かず、正しいパスワードで開くまで">

## スクリーンショット

| 鍵をかける前 | 暗号に変わる途中 |
| --- | --- |
| ![開いた錠に、読める状態の中身が見えている](docs/images/main-ja.png) | ![文字が一文字ずつ暗号に変わっている](docs/images/encrypting-ja.png) |
| **鍵をかけたあと** | **違うパスワード** |
| ![閉じた錠に暗号文が見えている](docs/images/locked-ja.png) | ![ピンがそろわず、鍵が回らない](docs/images/refused-ja.png) |

右上のボタンで、日本語と英語をいつでも切り替えられます(ファイルの処理中を除く)。選んだ言語は次回の起動時にも使います。初回は日本語です。

画面の名簿は架空のデータで、[samples/](samples/) に入っています。

## 主な機能

- **ファイルとフォルダ:** 1ファイルでも、下の階層を含むフォルダ全体でも処理できる。1件失敗しても残りを続け、失敗した件数を表示する
- **上書きしない:** 暗号化しても元のファイルは残る。同じ名前があれば `名簿 (1).csv` のように番号を付ける
- **固まらない画面:** 暗号化は別スレッドで行う
- **以前のファイルにも対応:** v1.0.0 で作った `.enc` も復号できる
- **日本語と英語の画面**

## セキュリティ

| 項目 | 方式 |
| --- | --- |
| 暗号化 | [cryptography](https://cryptography.io/) の Fernet(AES-128-CBC と HMAC-SHA256) |
| 鍵の導出 | PBKDF2-HMAC-SHA256、60万回 |
| ソルト | 操作ごとに作る32バイトの乱数 |

- ソルトと反復回数は `.enc` の先頭に保存する。どちらも秘密の情報ではない
- パスワードは保存もログ出力もしない。**忘れるとファイルは元に戻せません**
- 画面の鍵の形には起動ごとの乱数を混ぜているので、画面の写真からパスワードを絞り込めない
- 学習用のプロジェクトで、第三者によるセキュリティ監査は受けていない

ファイル形式は [docs/encryption_model_design.md](docs/encryption_model_design.md) に書いています。

## 起動方法

[uv](https://docs.astral.sh/uv/) が必要です。Python 3.15 がなければ uv が自動で入れます。Python 3.13 以上に対応しています。

```bash
git clone https://github.com/shim369/Python-Encryption-Tool.git
cd Python-Encryption-Tool
uv sync
uv run encryption-tool
```

`.env` などの設定ファイルを用意する必要はありません。アプリが保存するのは選んだ言語だけで、ユーザー設定フォルダ(macOS は `~/Library/Application Support`、Windows は `%APPDATA%`、Linux は `~/.config`)の `python-encryption-tool/settings.json` に書きます。

## 構成

```mermaid
flowchart LR
  subgraph gui["gui/"]
    window["main_window.py<br>操作の受け付けと進行"]
    scene["lock_scene.py<br>鍵と錠の描画"]
    motion["motion.py · key_shape.py<br>動きと鍵の形"]
  end
  i18n["i18n.py<br>日本語 / 英語"]
  subgraph services["services/"]
    file["file_service.py<br>ファイルとフォルダ"]
    preview["preview_service.py<br>錠の窓に出す文字"]
    cipher["cipher_service.py<br>Fernet"]
    hasher["crypto_hasher.py<br>ソルトと鍵の導出"]
    settings["settings_service.py<br>言語の保存"]
  end
  window --> scene
  window --> motion
  window --> i18n
  window --> file
  window --> preview
  window --> settings
  file --> cipher --> hasher
```

`models/` には処理結果やファイルの先頭情報のデータクラス、`utils/` にはログの設定とデコレータがあります。ログは、起動したフォルダの `logs/app_YYYYMMDD.log` に出ます。

## 使用技術

Python 3.15、CustomTkinter 6、cryptography 51、uv、Pytest、Ruff、Mypy(strict)、GitHub Actions

## 開発

```bash
uv run pytest
uv run ruff check .
uv run ruff format .
uv run mypy src tests
```

CI でも、プッシュとプルリクエストのたびに同じ確認をします。GUI のテストは実際に画面を開くため、CI のようにディスプレイがない環境では飛ばします。

画面の文言を増やすときは、コードに日本語で書き、英訳を [i18n.py](src/encryption_tool/i18n.py) の `ENGLISH` に追加します。訳が抜けているとテストが失敗します。

## 制限

- ファイル全体をメモリに読み込むため、数 GB のファイルには向かない

## ライセンス

[MIT](LICENSE)
