import hashlib
import os
from pathlib import Path
from typing import Self, TypedDict

# =====================================================================
# 1. Python 3.12+ の type 文（型エイリアス）の導入
# =====================================================================
type HashResultStr = str


# =====================================================================
# 2. TypedDict での total=False（一括オプション化）
# =====================================================================
class SaltConfig(TypedDict, total=False):
    length: int
    iterations: int


class CryptoHasher:
    """ハッシュ化とソルト生成・管理を担当するサービス層のコンポーネントクラス。"""

    def __init__(self, config: SaltConfig | None = None) -> None:
        # total=False なので、キーが一部欠けていても安全に get でデフォルト値を適用できる
        self.config: SaltConfig = config or {"length": 32, "iterations": 100000}
        self.length: int = self.config.get("length", 32)
        self.iterations: int = self.config.get("iterations", 100000)

    # =====================================================================
    # 3. 継承関係の型不整合を防ぐ Self 型の適用
    # =====================================================================
    @classmethod
    def create_default(cls) -> Self:
        """ファクトリメソッド。サブクラスが継承して呼び出しても、正しい自身の型を返す"""
        return cls()

    def generate_salt(self) -> bytes:
        """安全なOS固有のランダムソルト（secrets.token_bytes相当）を生成"""
        return os.urandom(self.length)

    def stretch_password(self, password: str, salt: bytes) -> HashResultStr:
        """hashlibによるストレッチング処理"""
        # hasher.update(password) は str 直渡しのため TypeError になる（updateは bytes-like 必須）
        hasher = hashlib.sha256()
        hasher.update(password.encode("utf-8"))  # 必ず bytes に変換して渡す
        hasher.update(salt)

        current_hash = hasher.digest()
        for _ in range(self.iterations - 1):
            current_hash = hashlib.sha256(current_hash + salt).digest()

        # アンダースコアなしの hexdigest() は、SHA-256であれば「必ず64文字」の16進数文字列を返す
        return hashlib.sha256(current_hash).hexdigest()

    def save_salt_file(self, target_path: Path, salt: bytes) -> None:
        """pathlibを活用したソルトファイルの保存管理（Pathの罠を検証する設計）"""

        # target_path.parts() と書くと、プロパティのため TypeError になる
        _path_parts = target_path.parts  # プロパティなので () はつけない

        # len(Path.parents) は、ルート（/）に到達するまでの親ディレクトリの総階層数を表す
        _parent_depth = len(target_path.parents)

        # ディレクトリを作成してソルトを書き込む
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(salt)
