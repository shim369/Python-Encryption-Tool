# Python Encryption Tool

English | [日本語](README.ja.md)

A desktop app that encrypts and decrypts files and folders with a password.
An animated key and padlock show what is happening: your password cuts the key, and locking turns the contents into ciphertext.

<img src="docs/images/demo-en.gif" width="720" alt="A customer list is locked, refuses a wrong password, and opens with the right one">

## Screenshots

| Before locking | Turning into ciphertext |
| --- | --- |
| ![Open padlock showing readable file contents](docs/images/main-en.png) | ![Text changing into ciphertext one character at a time](docs/images/encrypting-en.png) |
| **Locked** | **Wrong password** |
| ![Closed padlock showing ciphertext](docs/images/locked-en.png) | ![Key stuck in the lock because the pins do not line up](docs/images/refused-en.png) |

The switch at the top right changes the language between Japanese and English at any time, except while a file is being processed. Your choice is remembered the next time you open the app. The first launch is in Japanese.

The lists shown are fictional and are included in [samples/](samples/).

## Features

- **Files and folders:** encrypt or decrypt one file, or everything in a folder including subfolders. If one file fails, the rest still run, and the app reports how many failed.
- **Your files are never overwritten:** the original stays after encryption. If a name is taken, a number is added, as in `list (1).csv`.
- **Responsive window:** encryption runs on a separate thread.
- **Works with older files:** `.enc` files made with v1.0.0 can still be decrypted.
- **Japanese and English UI**

## Security

| Item | Method |
| --- | --- |
| Encryption | Fernet (AES-128-CBC with HMAC-SHA256) from [cryptography](https://cryptography.io/) |
| Key derivation | PBKDF2-HMAC-SHA256, 600,000 iterations |
| Salt | 32 random bytes, new for each operation |

- The salt and iteration count are stored at the start of each `.enc` file. They are not secret.
- The password is never saved or logged. **If you forget it, the files cannot be recovered.**
- The key shape on screen is mixed with a random value made at each launch, so a screenshot does not help anyone narrow down the password.
- This is a learning project and has not had an independent security audit.

The file format is described in [docs/encryption_model_design.md](docs/encryption_model_design.md) (Japanese).

## Getting started

You need [uv](https://docs.astral.sh/uv/). It installs Python 3.15 if you do not have it. Python 3.13 or later is supported.

```bash
git clone https://github.com/shim369/Python-Encryption-Tool.git
cd Python-Encryption-Tool
uv sync
uv run encryption-tool
```

No `.env` file or other configuration is needed. The app saves only the chosen language, in `python-encryption-tool/settings.json` under your user settings folder (`~/Library/Application Support` on macOS, `%APPDATA%` on Windows, `~/.config` on Linux).

## Architecture

```mermaid
flowchart LR
  subgraph gui["gui/"]
    window["main_window.py<br>input and flow"]
    scene["lock_scene.py<br>draws the key and lock"]
    motion["motion.py · key_shape.py<br>animation and key shape"]
  end
  i18n["i18n.py<br>Japanese / English"]
  subgraph services["services/"]
    file["file_service.py<br>files and folders"]
    preview["preview_service.py<br>text in the lock window"]
    cipher["cipher_service.py<br>Fernet"]
    hasher["crypto_hasher.py<br>salt and key derivation"]
    settings["settings_service.py<br>remembers the language"]
  end
  window --> scene
  window --> motion
  window --> i18n
  window --> file
  window --> preview
  window --> settings
  file --> cipher --> hasher
```

`models/` holds the data classes for results and the file header. `utils/` holds the logging setup and decorators. Logs are written to `logs/app_YYYYMMDD.log` in the folder you start the app from.

## Tech stack

Python 3.15, CustomTkinter 6, cryptography 51, uv, Pytest, Ruff, Mypy (strict), GitHub Actions

## Development

```bash
uv run pytest
uv run ruff check .
uv run ruff format .
uv run mypy src tests
```

CI runs the same checks on every push and pull request. The GUI tests open a real window, so they are skipped where there is no display, including CI.

To add on-screen text, write it in Japanese in the code and add its English version to `ENGLISH` in [i18n.py](src/encryption_tool/i18n.py). A test fails if a translation is missing.

## Limitations

- Each file is read into memory whole, so files of several gigabytes are not practical.

## License

[MIT](LICENSE)
