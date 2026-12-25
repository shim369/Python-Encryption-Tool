from cryptography.fernet import Fernet, InvalidToken

from encryption_tool.models.encrypted_header import EncryptedHeader
from encryption_tool.models.result import EncryptionResult
from encryption_tool.services.crypto_hasher import CryptoHasher

WRONG_KEY_MESSAGE = "無効な鍵、またはデータが改ざんされています。"


class CipherService:
    def __init__(self, hasher: CryptoHasher | None = None) -> None:
        """暗号化サービスを初期化。ハッシャーコンポーネントをコンポジション（has-a）可能にする"""
        # 鍵の導出とソルトの生成はハッシャーに委譲する
        self._hasher = hasher or CryptoHasher.create_default()

    def create_header(self) -> EncryptedHeader:
        """新しいソルトでヘッダーを作る。1回の操作につき1つ作り、フォルダ内の全ファイルで共有する"""
        return EncryptedHeader(salt=self._hasher.generate_salt(), iterations=self._hasher.kdf_iterations)

    def derive_key(self, password: str, header: EncryptedHeader | None) -> bytes:
        """ヘッダーに合った鍵を作る。ヘッダーがなければ旧形式とみなす"""
        if header is None:
            return self._hasher.derive_legacy_key(password)
        return self._hasher.derive_key(password, header.salt, header.iterations)

    @staticmethod
    def generate_key() -> bytes:
        """安全な共通鍵を生成する（Ch5: 戻り値の型ヒント）"""
        return Fernet.generate_key()

    def encrypt_bytes(self, byte_data: bytes, key: bytes) -> EncryptionResult:
        """バイト列（データ生）を暗号化し、結果オブジェクトを返す"""
        try:
            # 引数の key を使って Fernet インスタンスを作成し、暗号化
            f = Fernet(key)
            token = f.encrypt(byte_data)

            # 成功結果（success=True）をクラスに包んで返す
            return EncryptionResult(success=True, data=token)

        except Exception as e:
            # 予期せぬエラー時は、success=False とエラー内容を包んで返す
            return EncryptionResult(success=False, error_message=str(e))

    def decrypt_bytes(self, encrypted_data: bytes, key: bytes) -> EncryptionResult:
        """暗号文を復号し、結果オブジェクトを返す"""
        try:
            # 1. 引数の key を使って Fernet インスタンスを作成し、復号
            fernet = Fernet(key)

            # 2. 復号された生の bytes データをそのまま取得（動画やPDFにも対応するため decode はしない）
            decrypted_data = fernet.decrypt(encrypted_data)

            # 3. 成功結果を返す
            return EncryptionResult(success=True, data=decrypted_data)

        except InvalidToken:
            # 特定の例外をキャッチして安全なエラー結果を返す
            return EncryptionResult(
                success=False,
                error_message=WRONG_KEY_MESSAGE,
            )
        except Exception as e:
            return EncryptionResult(success=False, error_message=str(e))
