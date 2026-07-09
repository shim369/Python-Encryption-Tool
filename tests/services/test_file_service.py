import tempfile
from pathlib import Path
from unittest.mock import create_autospec

from encryption_tool.models.result import EncryptionResult
from encryption_tool.services.cipher_service import CipherService
from encryption_tool.services.file_service import FileService  # パスはプロジェクトの配置に合わせて調整してください

# =====================================================================
# 1. scan_dir のテスト（ジェネレータの挙動検証）
# =====================================================================


def test_scan_dir_returns_all_files() -> None:
    """フォルダ内のすべてのファイルが逐次返されるかを検証"""
    # 偽物の CipherService を準備
    mock_cipher = create_autospec(CipherService, instance=True)
    file_service = FileService(cipher_service=mock_cipher)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)

        # テスト用のファイルを3つ作成
        file1 = tmp_path / "test1.txt"
        file2 = tmp_path / "test2.log"
        file3 = tmp_path / "image.png"

        file1.touch()
        file2.touch()
        file3.touch()

        # スキャン結果を取得（ジェネレータを展開）
        scanned_files = list(file_service.scan_dir(tmp_path))

        # 拡張子に関係なく、すべてのファイルが検知されているか確認
        assert len(scanned_files) == 3
        assert file1 in scanned_files
        assert file2 in scanned_files
        assert file3 in scanned_files


# =====================================================================
# 2. encrypt_batch のテスト（正常系とモック連携）
# =====================================================================


def test_encrypt_batch_success() -> None:
    """ファイルが1つ存在するフォルダに対して、暗号化ファイルが正しく生成されるかを検証"""
    # 1. CipherService のモックを作成し、成功時のダミー戻り値を設定
    mock_cipher = create_autospec(CipherService, instance=True)
    mock_cipher.encrypt_bytes.return_value = EncryptionResult(success=True, data=b"encrypted_mock_data", error_message=None)

    file_service = FileService(cipher_service=mock_cipher)
    test_key = b"dummy_key_base64_44_bytes_placeholder_len"

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)

        # テスト用のターゲットファイルを作成
        target_file = tmp_path / "target.txt"
        target_file.write_bytes(b"raw_file_contents")

        # バッチ暗号化を実行
        file_service.encrypt_batch(tmp_path, test_key)

        # 【検証①】CipherService が正しい引数（ファイルの中身と鍵）で呼ばれたか
        mock_cipher.encrypt_bytes.assert_called_with(b"raw_file_contents", test_key)

        # 【検証②】暗号化ファイル（.enc）が正しく作られているか
        expected_enc_path = tmp_path / "target.txt.enc"
        assert expected_enc_path.exists() is True
        assert expected_enc_path.read_bytes() == b"encrypted_mock_data"


# =====================================================================
# 3. 異常系・境界条件テスト（空フォルダの ValueError ハンドリング）
# =====================================================================


def test_encrypt_batch_empty_directory_handles_value_error() -> None:
    """空のフォルダが渡された際、アンパックエラー（ValueError）を内部で安全にキャッチして早期リターンするかを検証"""
    mock_cipher = create_autospec(CipherService, instance=True)
    file_service = FileService(cipher_service=mock_cipher)
    test_key = b"dummy_key_base64_44_bytes_placeholder_len"

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)

        # 空フォルダの状態で実行（内部で first_file, *remaining_files = file_gen が ValueError を起こす）
        # テストがクラッシュ（FAILED）せず、安全に return されれば成功
        file_service.encrypt_batch(tmp_path, test_key)

        # 空フォルダなので、暗号化ロジックは1回も呼び出されていないはず
        mock_cipher.encrypt_bytes.assert_not_called()
