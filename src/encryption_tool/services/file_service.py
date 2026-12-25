from collections.abc import Callable, Generator
from pathlib import Path

from encryption_tool.models.batch_report import BatchReport, FileOutcome
from encryption_tool.models.encrypted_header import EncryptedHeader
from encryption_tool.services.cipher_service import WRONG_KEY_MESSAGE, CipherService
from encryption_tool.utils.decorators import measure_time
from encryption_tool.utils.logger import get_logger

ENCRYPTED_SUFFIX = ".enc"
# 進み具合の通知先: (処理が終わった件数, 全体の件数)
type ProgressCallback = Callable[[int, int], None]

logger = get_logger(__name__)


def is_encrypted_name(path: Path) -> bool:
    return path.suffix.lower() == ENCRYPTED_SUFFIX


class FileService:
    def __init__(self, cipher_service: CipherService) -> None:
        self.cipher_service = cipher_service

    def scan_dir(self, dir_path: Path) -> Generator[Path]:
        """フォルダ内のすべてのファイルを、下の階層も含めて逐次返す（シンボリックリンクは除く）"""
        for path in dir_path.rglob("*"):
            if path.is_file() and not path.is_symlink():
                yield path

    def encrypted_files(self, dir_path: Path) -> list[Path]:
        return sorted(path for path in self.scan_dir(dir_path) if is_encrypted_name(path))

    def plain_files(self, dir_path: Path) -> list[Path]:
        return sorted(path for path in self.scan_dir(dir_path) if not is_encrypted_name(path) and path.name != ".DS_Store")

    # =====================================================================
    # パスワードを使う入口（GUI から呼ぶ）
    # =====================================================================
    @measure_time
    def encrypt_path(self, target: Path, password: str, on_progress: ProgressCallback | None = None) -> BatchReport:
        """ファイル1件、またはフォルダ内の全ファイルを暗号化する。元のファイルは残す"""
        header = self.cipher_service.create_header()
        key = self.cipher_service.derive_key(password, header)
        files = self.plain_files(target) if target.is_dir() else [target]
        return self._run(files, lambda path: self._encrypt_file(path, key, header.to_bytes()), on_progress)

    @measure_time
    def decrypt_path(self, target: Path, password: str, on_progress: ProgressCallback | None = None) -> BatchReport:
        """.enc 1件、またはフォルダ内の全 .enc を復号する"""
        files = self.encrypted_files(target) if target.is_dir() else [target]
        # 同じ操作で暗号化したファイルはソルトが共通なので、時間のかかる鍵の計算は1回で済む
        keys: dict[EncryptedHeader | None, bytes] = {}
        return self._run(files, lambda path: self._decrypt_file(path, password, keys), on_progress)

    # =====================================================================
    # 鍵を直接渡す入口
    # =====================================================================
    def encrypt_batch(self, dir_path: Path, key: bytes, header: bytes = b"") -> BatchReport:
        """フォルダ内の全ファイルを、渡された鍵で暗号化する"""
        return self._run(self.plain_files(dir_path), lambda path: self._encrypt_file(path, key, header), None)

    # =====================================================================
    # 1件ずつの処理
    # =====================================================================
    @staticmethod
    def _run(files: list[Path], work: Callable[[Path], FileOutcome], on_progress: ProgressCallback | None) -> BatchReport:
        """1件失敗しても残りを続け、結果をすべて集める"""
        report = BatchReport()
        for done, path in enumerate(files, start=1):
            try:
                outcome = work(path)
            except (OSError, MemoryError) as error:
                outcome = FileOutcome(path, error=str(error) or type(error).__name__)
            if outcome.error:
                logger.error("処理に失敗: %s (%s)", path, outcome.error)
            else:
                logger.info("処理に成功: %s -> %s", path, outcome.output)
            report.outcomes.append(outcome)
            if on_progress:
                on_progress(done, len(files))
        return report

    def _encrypt_file(self, path: Path, key: bytes, header: bytes) -> FileOutcome:
        result = self.cipher_service.encrypt_bytes(path.read_bytes(), key)
        if not result.success or result.data is None:
            return FileOutcome(path, error=result.error_message)
        return FileOutcome(path, output=self._write_new(path.with_name(f"{path.name}{ENCRYPTED_SUFFIX}"), header + result.data))

    def _decrypt_file(self, path: Path, password: str, keys: dict[EncryptedHeader | None, bytes]) -> FileOutcome:
        try:
            header, token = EncryptedHeader.split(path.read_bytes())
        except ValueError as error:
            return FileOutcome(path, error=str(error))
        if header not in keys:
            keys[header] = self.cipher_service.derive_key(password, header)
        result = self.cipher_service.decrypt_bytes(token, keys[header])
        # 中身が空のファイルも正しい結果なので、None かどうかで判定する
        if not result.success or result.data is None:
            # 旧形式の鍵は、長さが合わないパスワードだと Fernet に渡す前に失敗する。これも鍵違いとして扱う
            wrong_key = result.error_message == WRONG_KEY_MESSAGE or header is None
            return FileOutcome(path, error=result.error_message, wrong_key=wrong_key)
        output = path.with_suffix("") if is_encrypted_name(path) else path.with_name(f"{path.name}.dec")
        return FileOutcome(path, output=self._write_new(output, result.data))

    @staticmethod
    def _write_new(wanted: Path, data: bytes) -> Path:
        """既存のファイルを上書きせずに書き込む。同じ名前があれば「名前 (1).txt」のように番号を付ける"""
        tail = ENCRYPTED_SUFFIX if is_encrypted_name(wanted) else ""
        inner = Path(wanted.name.removesuffix(tail))
        path, number = wanted, 0
        while True:
            try:
                with path.open("xb") as file:
                    try:
                        file.write(data)
                    except BaseException:
                        file.close()
                        path.unlink(missing_ok=True)
                        raise
                return path
            except FileExistsError:
                number += 1
                path = wanted.with_name(f"{inner.stem} ({number}){inner.suffix}{tail}")
