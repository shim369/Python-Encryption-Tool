import os
import queue
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, font

import customtkinter as ctk

from encryption_tool.gui import motion, theme
from encryption_tool.gui.key_shape import cut_key
from encryption_tool.gui.lock_scene import LockScene
from encryption_tool.i18n import Language, Text, verbatim
from encryption_tool.models.batch_report import BatchReport
from encryption_tool.models.preview import Preview
from encryption_tool.services.cipher_service import CipherService
from encryption_tool.services.file_service import FileService
from encryption_tool.services.preview_service import PreviewService
from encryption_tool.services.settings_service import SettingsService
from encryption_tool.utils.decorators import log_action
from encryption_tool.utils.logger import get_logger, setup_logger

# アプリ起動時に1回だけ初期化を実行
setup_logger()
logger = get_logger(__name__)

ctk.set_appearance_mode("Light")

_FRAME_MS = 16


@dataclass(frozen=True)
class _Done:
    """裏側の処理が終わったときに画面へ渡す結果"""

    locking: bool
    report: BatchReport | None
    error: str | None = None


class EncryptionGui(ctk.CTk):  # type: ignore[misc]
    def __init__(self, language: Language | None = None, settings: SettingsService | None = None) -> None:
        """language を渡さなければ、前回選んだ言語で始める"""
        super().__init__()
        self.cipher_service = CipherService()
        self.file_service = FileService(self.cipher_service)
        self.preview_service = PreviewService(self.file_service)

        self._target: Path | None = None
        self._settings = settings or SettingsService()
        self._language = language or self._settings.load_language()
        self._preview = self._empty_preview()
        self._preview_source: Path | None = None  # 錠の窓に中身を出しているファイル
        self._words: tuple[Text, tuple[Text, ...]] = (Text(""), ())
        self._secret = os.urandom(16)
        self._lock_teeth = cut_key("", self._secret)

        self._progress = 0.0  # 0 = 開いている、1 = 閉まっている
        self._refusal: float | None = None
        self._cipher: tuple[str, ...] = ("",) * 4  # 暗号化でできた .enc の先頭
        self._counter: Text | None = None  # フォルダを処理しているときの件数
        self._messages: queue.SimpleQueue[_Done | tuple[int, int]] = queue.SimpleQueue()
        self._waiting = False  # 裏側の処理が終わるのを待っている
        self._busy = False

        self.title("Python Encryption Tool")
        self.geometry(f"{theme.WIDTH}x{theme.STAGE_HEIGHT + theme.TRAY_HEIGHT}")
        self.resizable(False, False)
        self.configure(fg_color=theme.TRAY)
        self._build()
        self._show_idle(Text("ファイルを選んでください"), Text("鍵をかけると、中身が暗号に変わります"))

    # =====================================================================
    # 画面の組み立て
    # =====================================================================
    def _build(self) -> None:
        installed = set(font.families(self))
        body = theme.body_family(installed)
        scale = float(ctk.ScalingTracker.get_window_scaling(self))
        self.scene = LockScene(self, scale, theme.heading_family(installed), body, self._language)
        self.scene.pack(side="top")

        self.password_entry = ctk.CTkEntry(
            master=self.scene,
            width=340,
            height=54,
            show="•",
            corner_radius=10,
            border_width=2,
            border_color=theme.SILVER,
            fg_color=theme.PAPER,
            bg_color=theme.DAY,
            text_color=theme.INK,
            font=(body, 20),
        )
        self.scene.create_window(40 * scale, 216 * scale, window=self.password_entry, anchor="nw")
        self.password_entry.bind("<KeyRelease>", self._on_password_typed)
        self.password_entry.bind("<Return>", self._on_return)

        self.language_switch = ctk.CTkSegmentedButton(
            self.scene,
            values=[language.value for language in Language],
            command=self._on_language_selected,
            height=38,
            corner_radius=8,
            border_width=2,
            bg_color=theme.DAY,
            fg_color=theme.SILVER,
            selected_color=theme.YELLOW,
            selected_hover_color=theme.YELLOW,
            unselected_color=theme.PAPER,
            unselected_hover_color=theme.QUIET_HOVER,
            text_color=theme.INK,
            text_color_disabled=theme.INK,
            font=(body, 13, "bold"),
        )
        self.scene.create_window((theme.WIDTH - 20) * scale, 20 * scale, window=self.language_switch, anchor="ne")

        tray = ctk.CTkFrame(self, width=theme.WIDTH, height=theme.TRAY_HEIGHT, fg_color=theme.TRAY, corner_radius=0)
        tray.pack(side="top", fill="both", expand=True)
        self.file_label = ctk.CTkLabel(
            tray, text="", width=390, height=30, anchor="w", text_color=theme.INK, font=(body, 21, "bold")
        )
        self.file_label.place(x=40, y=30)

        def quiet(command: Callable[[], None]) -> ctk.CTkButton:
            return ctk.CTkButton(
                tray,
                text="",
                command=command,
                width=140,
                height=48,
                corner_radius=10,
                fg_color=theme.QUIET,
                hover_color=theme.QUIET_HOVER,
                text_color=theme.INK,
                text_color_disabled=theme.INK,
                font=(body, 15, "bold"),
            )

        def action(command: Callable[[], None], width: int) -> ctk.CTkButton:
            return ctk.CTkButton(
                tray,
                text="",
                command=command,
                width=width,
                height=62,
                corner_radius=12,
                border_width=2,
                border_color=theme.BODY,
                font=(body, 17, "bold"),
            )

        self.file_button = quiet(self._select_file)
        self.file_button.place(x=40, y=72)
        self.folder_button = quiet(self._select_folder)
        self.folder_button.place(x=188, y=72)
        self.decrypt_button = action(self._on_decrypt, 220)
        self.decrypt_button.place(x=452, y=51)
        self.encrypt_button = action(self._on_encrypt, 236)
        self.encrypt_button.place(x=684, y=51)
        self._label_widgets()

    # =====================================================================
    # 言語
    # =====================================================================
    def _on_language_selected(self, name: str) -> None:
        self.set_language(Language(name))
        self._settings.save_language(self._language)

    def set_language(self, language: Language) -> None:
        """画面に出ている文言を、状態を変えずに別の言語で出し直す"""
        if self._busy:
            return
        self._language = language
        self.scene.set_language(language)
        self._label_widgets()
        self._translate_preview()
        self._show_idle(self._words[0], *self._words[1])

    def _label_widgets(self) -> None:
        self.language_switch.set(self._language.value)
        for button, source in (
            (self.file_button, "ファイルを選ぶ"),
            (self.folder_button, "フォルダを選ぶ"),
            (self.decrypt_button, "鍵を開ける（復号）"),
            (self.encrypt_button, "鍵をかける（暗号化）"),
        ):
            button.configure(text=self._t(source))
            self._center_label(button)
        for button in self.language_switch._buttons_dict.values():
            self._center_label(button)

    @staticmethod
    def _center_label(button: ctk.CTkButton) -> None:
        """CustomTkinter は行の中央をそろえるので、字面が中央に来るように下の余白を足す"""
        label = button._text_label
        lift = theme.text_lift(font.Font(font=label.cget("font")))
        label.grid_configure(pady=(0, 2 * lift))

    def _translate_preview(self) -> None:
        """「2件のファイル」のように、錠の窓にも訳す行がある"""
        if self._target is None:
            self._preview = self._empty_preview()
        elif self._preview_source is not None and not self._preview.locked:
            try:
                preview = self.preview_service.build(self._preview_source, self._language)
            except OSError:
                return  # 元のファイルが消されていれば、今の表示のままにする
            if not preview.locked:
                self._preview = preview

    def _empty_preview(self) -> Preview:
        return Preview((self._t("ここにファイルの"), self._t("中身が出ます"), "", ""), locked=False)

    def _t(self, source: str) -> str:
        return Text(source).render(self._language)

    # =====================================================================
    # 対象とパスワード
    # =====================================================================
    def _select_file(self) -> None:
        if path := filedialog.askopenfilename(parent=self, title=self._t("ファイルを選ぶ")):
            self.open_target(Path(path))

    def _select_folder(self) -> None:
        if path := filedialog.askdirectory(parent=self, title=self._t("フォルダを選ぶ")):
            self.open_target(Path(path))

    def open_target(self, target: Path) -> None:
        """対象を切り替え、暗号化済みなら閉じた錠、そうでなければ開いた錠を見せる"""
        if self._busy:
            return
        try:
            preview = self.preview_service.build(target, self._language)
        except OSError as error:
            logger.error("読み込みに失敗: %s", error)
            self._show_idle(Text("読み込めませんでした"), verbatim(str(error.strerror or error)))
            return
        logger.info("対象を選択: %s", target)
        self._target, self._preview, self._preview_source = target, preview, target
        self._progress = 1.0 if preview.locked else 0.0
        # 前からあるファイルの鍵の形は分からないので、手元の鍵とは合わない形にしておく
        self._lock_teeth = cut_key(os.urandom(8).hex(), self._secret)
        if preview.locked:
            self._show_idle(Text("鍵がないと読めません"), Text("パスワードを入れて、鍵を開けてください"))
        else:
            self._show_idle(Text("まだ誰でも読めます"), Text("鍵をかけると、中身が暗号に変わります"))

    def _on_password_typed(self, _event: object) -> None:
        if not self._busy:
            self._draw()

    def _on_return(self, _event: object) -> None:
        if self._progress >= motion.SHUT:
            self._on_decrypt()
        else:
            self._on_encrypt()

    # =====================================================================
    # 暗号化と復号
    # =====================================================================
    @log_action("FILE_OR_DIR_ENCRYPT")
    def _on_encrypt(self) -> None:
        """暗号化ボタンが押されたときのイベントハンドラ"""
        ready = self._validate()
        if ready is None:
            return
        target, password = ready
        if self._progress == 1.0:
            self._say(Text("もう鍵がかかっています"), Text("別のファイルを選ぶか、鍵を開けてください"))
            return
        self._lock_teeth = cut_key(password, self._secret)
        self._start(True, lambda: self.file_service.encrypt_path(target, password, self._report_progress))
        self._animate(goal=1.0)

    @log_action("FILE_OR_DIR_DECRYPT")
    def _on_decrypt(self) -> None:
        """復号ボタンが押されたときのイベントハンドラ"""
        ready = self._validate()
        if ready is None:
            return
        target, password = ready
        if target.is_dir() and not self.file_service.encrypted_files(target):
            self._say(Text("暗号化したファイルがありません"), Text("フォルダの中に .enc が見つかりませんでした"))
            return
        if self._progress == 0.0:
            # 開いた錠から始めるときは、閉じた状態で見せる暗号文を先に用意する
            self._load_cipher(self.file_service.encrypted_files(target)[0] if target.is_dir() else target)
        # 鍵が合うかどうかは処理してみないと分からないので、結果が出てから鍵を動かす
        self._say(Text("鍵を確かめています"), verbatim(target.name))
        self._start(False, lambda: self.file_service.decrypt_path(target, password, self._report_progress))
        self._wait_for_decrypt()

    def _validate(self) -> tuple[Path, str] | None:
        if self._busy:
            return None
        if self._target is None:
            self._say(Text("ファイルを選んでください"), Text("左下のボタンから、ファイルかフォルダを選べます"))
            return None
        password = self.password_entry.get()
        if not password:
            self._say(Text("パスワードが空です"), Text("入力すると、鍵の形が決まります"))
            self.password_entry.focus_set()
            return None
        return self._target, password

    def _start(self, locking: bool, job: Callable[[], BatchReport]) -> None:
        """処理を別スレッドで走らせ、画面が固まらないようにする"""

        def work() -> None:
            try:
                self._messages.put(_Done(locking, job()))
            except Exception as error:
                logger.exception("想定外のエラー")
                self._messages.put(_Done(locking, None, str(error) or type(error).__name__))

        self._waiting = True
        self._set_busy(True)
        # daemon にしないので、途中でウィンドウを閉じても書き込みは最後まで終わる
        threading.Thread(target=work, name="encryption-worker", daemon=False).start()

    def _report_progress(self, done: int, total: int) -> None:
        self._messages.put((done, total))

    def _receive(self) -> _Done | None:
        """裏側から届いた通知を読む。tkinter の部品にはこのスレッドからだけ触る"""
        while not self._messages.empty():
            message = self._messages.get()
            if isinstance(message, _Done):
                self._waiting = False
                return message
            done, total = message
            if total > 1:
                self._counter = Text("{done} / {total} 件", done=done, total=total)
        return None

    # =====================================================================
    # 動き
    # =====================================================================
    def _animate(self, goal: float, done: _Done | None = None) -> None:
        """goal まで動かす。暗号化のときは、処理が終わるまで鍵を回したところで待つ"""
        locking = goal == 1.0
        self._counter = None
        last = time.perf_counter()
        result = done

        def step() -> None:
            nonlocal last, result
            now = time.perf_counter()
            # 描画が遅れても一気に飛ばないよう、1回に進む時間に上限を付ける
            amount = min((now - last) * 1000, 60) / motion.DURATION_MS
            last = now
            if self._waiting and (received := self._receive()):
                result = received
                if not self._accept(result):
                    return
            limit = motion.TURNED if self._waiting else 1.0
            self._progress = min(limit, self._progress + amount) if locking else max(0.0, self._progress - amount)
            if self._progress == goal and result is not None:
                self._finish(result)
                return
            self._say(Text(motion.step_label(self._progress, locking)), self._counter or verbatim(self._name()))
            self._draw()
            self.after(_FRAME_MS, step)

        step()

    def _accept(self, done: _Done) -> bool:
        """暗号化の結果を受け取る。1件も成功しなければ錠を開いた状態に戻す"""
        if done.report is None or not done.report.succeeded:
            self._progress = 0.0
            self._set_busy(False)
            self._show_idle(Text("暗号化できませんでした"), self._reason(done))
            return False
        output = done.report.succeeded[0].output
        if output is not None:
            self._load_cipher(output)
        return True

    def _wait_for_decrypt(self) -> None:
        self._counter = None
        done = self._receive()
        if done is None:
            if self._counter:
                self._say(Text("鍵を確かめています"), self._counter)
            self.after(_FRAME_MS, self._wait_for_decrypt)
            return
        if done.report is None or not done.report.succeeded:
            if done.report is not None and done.report.is_wrong_key:
                self._refuse()
                return
            self._set_busy(False)
            self._show_idle(Text("復号できませんでした"), self._reason(done))
            return
        output = done.report.succeeded[0].output
        shown = self._target if self._target is not None and self._target.is_dir() else output
        if shown is not None:
            cipher = self._cipher_lines()
            self._preview_source = output if shown.is_dir() and output is not None else shown
            plain = self.preview_service.build(self._preview_source, self._language)
            self._preview = Preview(plain.lines, locked=False)
            self._cipher = cipher
        self._lock_teeth = cut_key(self.password_entry.get(), self._secret)
        self._progress = 1.0
        self._animate(goal=0.0, done=done)

    def _refuse(self) -> None:
        """違うパスワード。鍵は入るがピンがそろわず、回らない"""
        logger.warning("パスワードが違うため復号できませんでした")
        before, self._progress = self._progress, 1.0
        started = time.perf_counter()

        def step() -> None:
            self._refusal = (time.perf_counter() - started) * 1000 / motion.REFUSAL_MS
            if self._refusal >= 1:
                self._refusal, self._progress = None, before
                self._set_busy(False)
                self._draw()
                self.password_entry.focus_set()
                return
            if self._refusal > 0.3:
                self._say(Text("この鍵では開きません"), Text("パスワードが違います。入力し直してください"))
            self._draw()
            self.after(_FRAME_MS, step)

        step()

    def _finish(self, done: _Done) -> None:
        self._set_busy(False)
        report = done.report
        if report is None or self._target is None:
            return
        # 続けて反対の操作ができるよう、できたファイルを次の対象にする
        if not self._target.is_dir() and (output := report.succeeded[0].output) is not None:
            self._target = output
        if len(report.outcomes) == 1:
            name = self._target.name if not self._target.is_dir() else Path(str(report.succeeded[0].output)).name
            sub = [Text("出力: {name}", name=name)]
        else:
            source = "{count}件を暗号化しました" if done.locking else "{count}件を復号しました"
            sub = [Text(source, count=len(report.succeeded))]
        if report.failed:
            sub.append(Text("（{count}件は失敗。詳しくはログへ）", count=len(report.failed)))
        elif done.locking:
            sub.append(Text("（元のファイルは残っています）"))
        self._show_idle(Text("鍵がないと読めません" if done.locking else "まだ誰でも読めます"), *sub)

    # =====================================================================
    # 表示
    # =====================================================================
    def _say(self, heading: Text, *sub: Text) -> None:
        self._words = (heading, sub)
        self.scene.set_words(heading.render(self._language), "".join(part.render(self._language) for part in sub))

    def _show_idle(self, heading: Text, *sub: Text) -> None:
        self._say(heading, *sub)
        self.file_label.configure(text=self._name() or self._t("まだ選んでいません"))
        self._draw()

    def _name(self) -> str:
        if self._target is None:
            return ""
        name = self._target.name
        return name if len(name) <= 24 else f"{name[:12]}…{name[-11:]}"

    @staticmethod
    def _reason(done: _Done) -> Text:
        if done.report is None:
            return Text(done.error or "")
        if not done.report.outcomes:
            return Text("対象のファイルがありません")
        return Text(done.report.outcomes[0].error or "")

    def _cipher_lines(self) -> tuple[str, ...]:
        return self._preview.lines if self._preview.locked else self._cipher

    def _load_cipher(self, output: Path) -> None:
        """錠の窓に、実際にできた暗号文の先頭を出す"""
        try:
            with output.open("rb") as file:
                self._cipher = self.preview_service.cipher_lines(file.read(256))
        except OSError as error:
            logger.warning("暗号文の表示用の読み込みに失敗: %s", error)

    def _draw(self) -> None:
        self.scene.set_contents(self._preview.lines if not self._preview.locked else ("",) * 4, self._cipher_lines())
        self.scene.set_teeth(cut_key(self.password_entry.get(), self._secret), self._lock_teeth)
        self.scene.draw(motion.pose_at(self._progress, self._refusal))
        self.password_entry.configure(bg_color=theme.NIGHT if self.scene.is_dark_at(210, 243) else theme.DAY)
        self.language_switch.configure(bg_color=theme.NIGHT if self.scene.is_dark_at(880, 35) else theme.DAY)
        self._highlight(self.decrypt_button, self._progress >= motion.SHUT)
        self._highlight(self.encrypt_button, self._progress < motion.SHUT)

    @staticmethod
    def _highlight(button: ctk.CTkButton, primary: bool) -> None:
        """今の状態で次に押すボタンを塗りつぶす"""
        fill, ink = (theme.BODY, "#FFFFFF") if primary else (theme.TRAY, theme.BODY)
        if button.cget("fg_color") != fill:
            hover = theme.BODY_HOVER if primary else theme.QUIET
            button.configure(fg_color=fill, hover_color=hover, text_color=ink, text_color_disabled=ink)

    def _set_busy(self, busy: bool) -> None:
        """処理中は、対象やパスワードが途中で変わらないようにする"""
        self._busy = busy
        state = "disabled" if busy else "normal"
        for widget in (
            self.password_entry,
            self.file_button,
            self.folder_button,
            self.decrypt_button,
            self.encrypt_button,
            self.language_switch,
        ):
            widget.configure(state=state)
