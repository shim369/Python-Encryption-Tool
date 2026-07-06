from collections.abc import Generator
from pathlib import Path

from encryption_tool.services.cipher_service import CipherService


class FileService:
    def __init__(self, cipher_service: CipherService) -> None:
        self.cipher_service = cipher_service

    def scan_dir(self, dir_path: Path) -> Generator[Path, None, None]:
        """指定されたフォルダ内のテキストファイルを逐次返すジェネレーター"""
        yield from dir_path.glob("*.txt")

    def encrypt_batch(self, dir_path: Path, key: bytes) -> None:
        """フォルダ内のファイルを一括暗号化する（ここで罠を検証）"""
        file_gen = self.scan_dir(dir_path)

        # len(file_gen)  # 破ると TypeError (ジェネレーターは全体の長さを持たない)
        # files = list(file_gen)  # 破ると MemoryError のリスク

        # アンパックを使ってファイルの切り分け
        try:
            first_file, *remaining_files = file_gen
        except ValueError:
            print("エラー: 対象のテキストファイルが1つも見つかりませんでした。")
            return
        # 3. それぞれに対して、cipher_service を使ってファイルの切り分け
        # 先頭のファイルを処理
        print(f"先行処理を開始: {first_file.name}")
        text = first_file.read_text(encoding="utf-8")
        result = self.cipher_service.encrypt_text(text, key)
        if result.success and result.data:
            # 拡張子を .enc に変更してバイナリとして保存
            enc_path = first_file.with_suffix(".enc")
            enc_path.write_bytes(result.data)

        # 残りのファイルをループで処理
        print(f"残りの {len(remaining_files)} 件を一括処理します...")
        for file_path in remaining_files:
            text = file_path.read_text(encoding="utf-8")
            result = self.cipher_service.encrypt_text(text, key)
            if result.success and result.data:
                enc_path = file_path.with_suffix(".enc")
                enc_path.write_bytes(result.data)
