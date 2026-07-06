from collections.abc import Generator
from pathlib import Path

from encryption_tool.services.cipher_service import CipherService


class FileService:
    def __init__(self, cipher_service: CipherService) -> None:
        self.cipher_service = cipher_service

    def scan_dir(self, dir_path: Path) -> Generator[Path, None, None]:
        """フォルダ内のすべてのファイルを逐次返す（.txt だけでなく全ファイル対象）"""
        yield from dir_path.glob("*")

    def encrypt_batch(self, dir_path: Path, key: bytes) -> None:
        file_gen = self.scan_dir(dir_path)

        try:
            first_file, *remaining_files = file_gen
        except ValueError:
            return

        # --- ファイル処理の部分 ---
        all_data = first_file.read_bytes()

        # CipherService の encrypt_text は bytes もそのまま受け取れるように少しだけ調整
        result = self.cipher_service.encrypt_bytes(all_data, key)

        if result.success and result.data:
            # 元のファイル名＋ .enc という暗号化ファイルを作る
            enc_path = first_file.with_name(f"{first_file.name}.enc")
            enc_path.write_bytes(result.data)

            # 元のファイルを削除すれば、完全な暗号化フォルダの完成
            # first_file.unlink()
