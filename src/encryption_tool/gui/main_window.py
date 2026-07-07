from tkinter import filedialog, messagebox

import customtkinter as ctk

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("dark-blue")


class EncryptionGui(ctk.CTk):  # type: ignore[misc]
    def __init__(self) -> None:
        super().__init__()

        self.title("Python Encryption Tool")
        self.geometry("400x600")  # 縦長のレイアウトに合わせて調整

        # ウィンドウ全体の伸縮設定
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # メインパネル（画面全体に広がるように変更）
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

        # 2. ファイル選択エリア（横並びにするためにサブフレームを作成）
        self.file_frame = ctk.CTkFrame(master=self.main_panel, fg_color="transparent")
        self.file_frame.pack(padx=20, pady=10, fill="x")

        self.file_entry = ctk.CTkEntry(
            master=self.file_frame,
            placeholder_text="ファイルを選択してください",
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
            command=self._on_decrypt,  # タイポを修正
            width=300,
        )
        self.decrypt_button.pack(padx=20, pady=10)

        # 5. 結果表示エリア
        self.result_textbox = ctk.CTkTextbox(master=self.main_panel, width=300, height=150)
        self.result_textbox.pack(padx=20, pady=20, expand=True, fill="both")

    def _select_file(self) -> None:
        """ファイル選択ダイアログを開き、パスを入力欄に反映する"""
        file_path = filedialog.askopenfilename()
        if file_path:
            # 既存の文字を消して、新しいパスを挿入
            self.file_entry.delete(0, ctk.END)
            self.file_entry.insert(0, file_path)

    def _on_encrypt(self) -> None:
        """暗号化ボタンが押されたときのイベントハンドラ"""
        # パスワードが空文字かどうかをチェックする
        password = self.password_entry.get()
        if not password:
            messagebox.showwarning("入力エラー", "パスワードを入力してください。")
            return

        # エントリーから選択されたパスを取得
        target_path = self.file_entry.get()

        # 未入力、または初期文字のままの場合にエラーを出す
        if not target_path or target_path == "ファイルが選択されていません":
            messagebox.showwarning("選択エラー", "対象のファイルまたはフォルダを選択してください。")
            return

        # チェックがすべて通ったら、f-stringを使ってログを出す
        print(f"[DEBUG] バリデーション成功: パスワード入力OK, 対象パス: {target_path}")
        pass

        self.result_textbox.delete("1.0", ctk.END)
        self.result_textbox.insert("1.0", "【システム】暗号化処理を開始します...（未実装）")

    def _on_decrypt(self) -> None:
        """復号ボタンが押されたときのイベントハンドラ"""
        self.result_textbox.delete("1.0", ctk.END)
        self.result_textbox.insert("1.0", "【システム】復号処理を開始します...（未実装）")
