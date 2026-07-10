import asyncio
from collections.abc import AsyncGenerator


class AsyncStreamService:
    """大容量ファイルやネットワーク経由の暗号化データをストリーミング処理するサービス"""

    def __init__(self, chunk_size: int = 1024) -> None:
        self.chunk_size = chunk_size

    async def read_chunks(self, data: bytes) -> AsyncGenerator[bytes]:
        """データを指定したチャンクサイズごとに非同期ジェネレータで返す"""
        for i in range(0, len(data), self.chunk_size):
            await asyncio.sleep(0)  # イベントループに一時的に制御を譲る（非同期のシミュレート）
            yield data[i : i + self.chunk_size]
