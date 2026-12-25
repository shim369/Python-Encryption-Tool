import struct
from dataclasses import dataclass
from typing import Self

MAGIC = b"PETENC"
VERSION = 2
# 壊れたファイルや細工されたファイルで、鍵の計算が終わらなくなるのを防ぐ上限
MAX_ITERATIONS = 10_000_000
FERNET_PREFIX = b"gAAAA"

_LAYOUT = struct.Struct(">6sBIB")


@dataclass(frozen=True)
class EncryptedHeader:
    """.enc の先頭に置く、鍵を作り直すための情報。

    並び: 識別子(6) / 形式の版(1) / 反復回数(4) / ソルト長(1) / ソルト / Fernet トークン
    ソルトと反復回数は秘密ではないので、そのまま書き込んでよい。
    """

    salt: bytes
    iterations: int

    def to_bytes(self) -> bytes:
        return _LAYOUT.pack(MAGIC, VERSION, self.iterations, len(self.salt)) + self.salt

    @classmethod
    def split(cls, blob: bytes) -> tuple[Self | None, bytes]:
        """ファイルの中身をヘッダーとトークンに分ける。旧形式ならヘッダーは None。

        このツールで暗号化したファイルでなければ ValueError。
        """
        if blob.startswith(FERNET_PREFIX):
            return None, blob
        if not blob.startswith(MAGIC) or len(blob) < _LAYOUT.size:
            raise ValueError("このツールで暗号化したファイルではありません")
        _magic, version, iterations, salt_length = _LAYOUT.unpack_from(blob)
        if version != VERSION:
            raise ValueError("対応していない形式です")
        end = _LAYOUT.size + salt_length
        if not 0 < iterations <= MAX_ITERATIONS or salt_length == 0 or len(blob) <= end:
            raise ValueError("ファイルが壊れています")
        return cls(salt=blob[_LAYOUT.size : end], iterations=iterations), blob[end:]
