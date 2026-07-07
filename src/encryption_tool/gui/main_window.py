import base64
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from encryption_tool.services.cipher_service import CipherService
from encryption_tool.services.file_service import FileService

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("dark-blue")


class EncryptionGui(ctk.CTk):  # type: ignore[misc]
    def __init__(self) -> None:
        super().__init__()
        # 裏方のサービスをインスタンス化して保持
        self.cipher_service = CipherService()
        self.file_service = FileService(self.cipher_service)

        self.title("Python Encryption Tool")
        self.geometry("400x600")

        # ウィンドウ全体の伸縮設定
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # メインパネル
        self.main_panel = ctk.CTkFrame(master=self, corner_radius=10)
        self.main_panel.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")

        # 1. パスワード入力欄
        self.password_entry = ctk.CTkEntry(
            master=self.main_panel,
            placeholder_text="パスワードを入力",
            width=300,
            show="*",
        )
        self.password_entry.pack(padx=20, pady=10)

        # 2. ファイル選択エリア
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

        # 3. 実行ボタン（暗号化）
        self.encrypt_button = ctk.CTkButton(
            master=self.main_panel,
            text="暗号化実行",
            command=self._on_encrypt,
            width=300,
        )
        self.encrypt_button.pack(padx=20, pady=10)

        # 4. 実行ボタン（復号）
        self.decrypt_button = ctk.CTkButton(
            master=self.main_panel,
            text="復号実行",
            command=self._on_decrypt,
            width=300,
        )
        self.decrypt_button.pack(padx=20, pady=10)

        # 5. 結果表示エリア
        self.result_textbox = ctk.CTkTextbox(master=self.main_panel, width=300, height=150)
        self.result_textbox.pack(padx=20, pady=20, expand=True, fill="both")

    def _select_file(self) -> None:
        """ファイルまたはフォルダの選択ダイアログを開く"""
        # 拡張性を考えて、ファイルでもフォルダでもパスを取得できるようにする
        file_path = filedialog.askopenfilename()
        if not file_path:
            # ファイルが選ばれなかった場合はフォルダ選択を試みる
            file_path = filedialog.askdirectory()

        if file_path:
            self.file_entry.delete(0, ctk.END)
            self.file_entry.insert(0, file_path)

    def _derive_key(self, password: str) -> bytes:
        """【簡易版】パスワード文字列を強引に32バイトの鍵（bytes）に変換する"""
        padded = password.ljust(32)[:32]
        return base64.urlsafe_b64encode(padded.encode("utf-8"))

    def _on_encrypt(self) -> None:
        """暗号化ボタンが押されたときのイベントハンドラ"""
        password = self.password_entry.get()
        if not password:
            messagebox.showwarning("入力エラー", "パスワードを入力してください。")
            return

        target_path_str = self.file_entry.get()
        if not target_path_str or target_path_str == "ファイルまたはフォルダを選択してください":
            messagebox.showwarning("選択エラー", "対象のファイルまたはフォルダを選択してください。")
            return

        print(f"[DEBUG] バリデーション成功: パスワード入力OK, 対象パス: {target_path_str}")

        self.result_textbox.delete("1.0", ctk.END)
        self.result_textbox.insert("1.0", "【システム】暗号化処理を開始します...\n")

        # 鍵とパスの生成
        key = self._derive_key(password)
        target_path = Path(target_path_str)

        if target_path.is_dir():
            # フォルダの場合は一括処理
            self.file_service.encrypt_batch(target_path, key)
            self.result_textbox.insert(ctk.END, "【システム】フォルダ内の暗号化が完了しました！\n")
        elif target_path.is_file():
            # ファイル単体の場合の処理
            data = target_path.read_bytes()
            result = self.cipher_service.encrypt_bytes(data, key)
            if result.success and result.data:
                enc_path = target_path.with_name(f"{target_path.name}.enc")
                enc_path.write_bytes(result.data)
                self.result_textbox.insert(ctk.END, f"【システム】ファイル単体の暗号化が完了しました！\n出力: {enc_path.name}\n")
            else:
                self.result_textbox.insert(ctk.END, f"【エラー】暗号化に失敗しました: {result.error_message}\n")
        else:
            messagebox.showerror("エラー", "有効なファイルまたはフォルダではありません。")

    def _on_decrypt(self) -> None:
        """復号ボタンが押されたときのイベントハンドラ"""
        # 1. パスワードとパスのバリデーション（暗号化と同じ）
        password = self.password_entry.get()
        if not password:
            messagebox.showwarning("入力エラー", "パスワードを入力してください。")
            return

        target_path_str = self.file_entry.get()
        if not target_path_str or target_path_str == "ファイルまたはフォルダを選択してください":
            messagebox.showwarning("選択エラー", "対象のファイルまたはフォルダを選択してください。")
            return

        self.result_textbox.delete("1.0", ctk.END)
        self.result_textbox.insert("1.0", "【システム】復号処理を開始します...\n")

        # 2. 鍵の準備とPathオブジェクト化
        key = self._derive_key(password)
        target_path = Path(target_path_str)

        # 3. ファイル単体の場合の復号ロジック
        if target_path.is_file():
            # 暗号化されたバイナリデータを読み込む
            encrypted_data = target_path.read_bytes()

            # decrypt_bytes を呼び出す
            result = self.cipher_service.decrypt_bytes(encrypted_data, key)

            if result.success and result.data:
                # 拡張子から .enc を取り除く（例: test.txt.enc -> test.txt）
                # もし末尾が .enc でなければ、後ろに .dec などをつける安全設計
                if target_path.suffix == ".enc":
                    dec_path = target_path.with_suffix("")
                else:
                    dec_path = target_path.with_name(f"{target_path.name}.dec")

                # 復号された生のバイナリを書き出す
                dec_path.write_bytes(result.data)
                self.result_textbox.insert(ctk.END, f"【システム】復号が完了しました！\n出力: {dec_path.name}\n")
            else:
                # 鍵が違ったり、データが壊れている場合はここに落ちる（InvalidTokenなど）
                self.result_textbox.insert(ctk.END, f"【エラー】復号に失敗しました:\n{result.error_message}\n")
        elif target_path.is_dir():
            self.result_textbox.insert(ctk.END, "【システム】フォルダの一括復号は現在未実装です。\n")
        else:
            messagebox.showerror("エラー", "有効なファイルではありません。")
