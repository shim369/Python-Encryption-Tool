import base64
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from encryption_tool.services.cipher_service import CipherService
from encryption_tool.services.file_service import FileService
from encryption_tool.utils.decorators import log_action, measure_time
from encryption_tool.utils.logger import get_logger, setup_logger

# アプリ起動時に1回だけ初期化を実行
setup_logger()
logger = get_logger(__name__)

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("dark-blue")


class EncryptionGui(ctk.CTk):  # type: ignore[misc]
    def __init__(self) -> None:
        super().__init__()
        self.cipher_service = CipherService()
        self.file_service = FileService(self.cipher_service)

        self.title("Python Encryption Tool")
        self.geometry("400x600")

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.main_panel = ctk.CTkFrame(master=self, corner_radius=10)
        self.main_panel.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")

        self.password_entry = ctk.CTkEntry(
            master=self.main_panel,
            placeholder_text="パスワードを入力",
            width=300,
            show="*",
        )
        self.password_entry.pack(padx=20, pady=10)

        self.file_frame = ctk.CTkFrame(master=self.main_panel, fg_color="transparent")
        self.file_frame.pack(padx=20, pady=10, fill="x")

        self.file_entry = ctk.CTkEntry(
            master=self.file_frame,
            placeholder_text="ファイルまたはフォルダを選択してください",
            width=200,
        )
        self.file_entry.pack(side="left", padx=(0, 10), expand=True, fill="x")

        self.file_button = ctk.CTkButton(
            master=self.file_frame,
            text="参照...",
            command=self._select_file,
            width=80,
        )
        self.file_button.pack(side="right")

        self.encrypt_button = ctk.CTkButton(
            master=self.main_panel,
            text="暗号化実行",
            command=self._on_encrypt,
            width=300,
        )
        self.encrypt_button.pack(padx=20, pady=10)

        self.decrypt_button = ctk.CTkButton(
            master=self.main_panel,
            text="復号実行",
            command=self._on_decrypt,
            width=300,
        )
        self.decrypt_button.pack(padx=20, pady=10)

        self.result_textbox = ctk.CTkTextbox(master=self.main_panel, width=300, height=150)
        self.result_textbox.pack(padx=20, pady=20, expand=True, fill="both")

    def _select_file(self) -> None:
        file_path = filedialog.askopenfilename()
        if not file_path:
            file_path = filedialog.askdirectory()

        if file_path:
            self.file_entry.delete(0, ctk.END)
            self.file_entry.insert(0, file_path)

    def _derive_key(self, password: str) -> bytes:
        padded = password.ljust(32)[:32]
        return base64.urlsafe_b64encode(padded.encode("utf-8"))

    # =====================================================================
    # 複数デコレータの適用（measure_time が外側、log_action が内側で実行される）
    # =====================================================================
    @measure_time
    @log_action("FILE_OR_DIR_ENCRYPT")
    def _on_encrypt(self) -> None:
        """暗号化ボタンが押されたときのイベントハンドラ"""
        password = self.password_entry.get()
        if not password:
            logger.warning("入力エラー: パスワードが未入力です。")
            messagebox.showwarning("入力エラー", "パスワードを入力してください。")
            return

        target_path_str = self.file_entry.get()
        if not target_path_str or target_path_str == "ファイルまたはフォルダを選択してください":
            logger.warning("選択エラー: 対象パスが指定されていません。")
            messagebox.showwarning("選択エラー", "対象のファイルまたはフォルダを選択してください。")
            return

        logger.info("暗号化バリデーション成功: 対象パス=%s", target_path_str)

        self.result_textbox.delete("1.0", ctk.END)
        self.result_textbox.insert("1.0", "【システム】暗号化処理を開始します...\n")

        key = self._derive_key(password)
        target_path = Path(target_path_str)

        if target_path.is_dir():
            logger.info("フォルダ一括暗号化を開始: %s", target_path)
            self.file_service.encrypt_batch(target_path, key)
            self.result_textbox.insert(ctk.END, "【システム】フォルダ内の暗号化が完了しました！\n")
        elif target_path.is_file():
            logger.info("ファイル単体暗号化を開始: %s", target_path)
            data = target_path.read_bytes()
            result = self.cipher_service.encrypt_bytes(data, key)
            if result.success and result.data:
                enc_path = target_path.with_name(f"{target_path.name}.enc")
                enc_path.write_bytes(result.data)
                logger.info("ファイル暗号化成功: 出力=%s", enc_path.name)
                self.result_textbox.insert(ctk.END, f"【システム】ファイル単体の暗号化が完了しました！\n出力: {enc_path.name}\n")
            else:
                logger.error("ファイル暗号化失敗: %s", result.error_message)
                self.result_textbox.insert(ctk.END, f"【エラー】暗号化に失敗しました: {result.error_message}\n")
        else:
            logger.error("無効なパス指定: %s", target_path_str)
            messagebox.showerror("エラー", "有効なファイルまたはフォルダではありません。")

    @measure_time
    @log_action("FILE_DECRYPT")
    def _on_decrypt(self) -> None:
        """復号ボタンが押されたときのイベントハンドラ"""
        password = self.password_entry.get()
        if not password:
            logger.warning("入力エラー: パスワードが未入力です。")
            messagebox.showwarning("入力エラー", "パスワードを入力してください。")
            return

        target_path_str = self.file_entry.get()
        if not target_path_str or target_path_str == "ファイルまたはフォルダを選択してください":
            logger.warning("選択エラー: 対象パスが指定されていません。")
            messagebox.showwarning("選択エラー", "対象のファイルまたはフォルダを選択してください。")
            return

        logger.info("復号バリデーション成功: 対象パス=%s", target_path_str)

        self.result_textbox.delete("1.0", ctk.END)
        self.result_textbox.insert("1.0", "【システム】復号処理を開始します...\n")

        key = self._derive_key(password)
        target_path = Path(target_path_str)

        if target_path.is_file():
            logger.info("ファイル単体復号を開始: %s", target_path)
            encrypted_data = target_path.read_bytes()
            result = self.cipher_service.decrypt_bytes(encrypted_data, key)

            if result.success and result.data:
                if target_path.suffix == ".enc":
                    dec_path = target_path.with_suffix("")
                else:
                    dec_path = target_path.with_name(f"{target_path.name}.dec")

                dec_path.write_bytes(result.data)
                logger.info("ファイル復号成功: 出力=%s", dec_path.name)
                self.result_textbox.insert(ctk.END, f"【システム】復号が完了しました！\n出力: {dec_path.name}\n")
            else:
                logger.error("ファイル復号失敗（鍵不一致等の可能性）: %s", result.error_message)
                self.result_textbox.insert(ctk.END, f"【エラー】復号に失敗しました:\n{result.error_message}\n")
        elif target_path.is_dir():
            logger.warning("フォルダ復号未対応の警告: %s", target_path)
            self.result_textbox.insert(ctk.END, "【システム】フォルダの一括復号は現在未実装です。\n")
        else:
            logger.error("無効なパス指定: %s", target_path_str)
            messagebox.showerror("エラー", "有効なファイルではありません。")
