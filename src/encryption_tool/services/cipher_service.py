from cryptography.exceptions import InvalidToken
from cryptography.fernet import Fernet

from encryption_tool.models.result import EncryptionResult


class CipherService:
    def __init__(self) -> None:
        pass

    @staticmethod
    def generate_key() -> bytes:
        """安全な共通鍵を生成する（Ch5: 戻り値の型ヒント）"""
        return Fernet.generate_key()  # 戻り値をしっかり return する

    def encrypt_text(self, text: str, key: bytes) -> EncryptionResult:
        """文字列を暗号化し、結果オブジェクトを返す"""
        try:
            # 1. str を bytes に変換
            byte_data = text.encode("utf-8")

            # 2. 引数の key を使って Fernet インスタンスを作成し、暗号化
            f = Fernet(key)
            token = f.encrypt(byte_data)

            # 3. 成功結果（success=True）をクラスに包んで返す
            return EncryptionResult(success=True, data=token)

        except Exception as e:
            # 予期せぬエラー時は、success=False とエラー内容を包んで返す
            return EncryptionResult(success=False, error_message=str(e))

    def decrypt_text(self, encrypted_data: bytes, key: bytes) -> EncryptionResult:
        """暗号文を復号し、結果オブジェクトを返す"""
        try:
            # 1. 引数の key を使って Fernet インスタンスを作成し、復号
            fernet = Fernet(key)
            # 2. 復号された bytes を str に変換
            decrypted_message = fernet.decrypt(encrypted_data).decode("utf-8")

            # 3. 成功結果を返す
            # ここではモデルの data: bytes | None に合わせて、復号した文字列を再度 bytes にして格納します
            return EncryptionResult(success=True, data=decrypted_message.encode("utf-8"))

        except InvalidToken:
            # 特定の例外をキャッチして安全なエラー結果を返す
            return EncryptionResult(success=False, error_message="無効な鍵、またはデータが改ざんされています。")
        except Exception as e:
            return EncryptionResult(success=False, error_message=str(e))
