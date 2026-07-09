import asyncio
import os
import shutil
import tempfile
from collections.abc import AsyncGenerator
from unittest.mock import MagicMock, create_autospec, patch

import pytest

# =====================================================================
# 1. Mock・シグネチャ検証（autospec, spec_set, unsafe, assert_called_with）
# =====================================================================


class TargetService:
    """テスト対象となる想定のサービス層クラス"""

    def execute_logic(self, user_id: int, mode: str = "safe") -> str:
        return f"User {user_id} executed in {mode} mode."


def test_mock_advanced_features() -> None:
    """autospec, spec_set, unsafe, assert_called_with の厳密な仕様検証"""

    # create_autospec(autospec=True)
    # 元のクラスのシグネチャを模倣するため、存在しない引数（email）を渡すと TypeError になる
    mock_service = create_autospec(TargetService, instance=True)

    with pytest.raises(TypeError):
        mock_service.execute_logic(user_id=123, email="test@example.com")  # type: ignore[call-arg]

    # spec_set = True
    # 指定したオブジェクトに存在しない属性の「取得」だけでなく「代入（セット）」にも AttributeError を課す
    mock_strict = MagicMock(spec_set=TargetService)

    with pytest.raises(AttributeError):
        mock_strict.undefined_attribute = "value"  # 存在しない属性への代入を厳格にブロック

    # unsafe=False （Python 3.5以降のデフォルト保護機能）
    # 'assert' や 'assret' で始まる存在しないメソッドへのアクセスを禁止し、タイポによるテストのサイレントパスを防ぐ
    mock_safe = MagicMock(unsafe=False)

    with pytest.raises(AttributeError):
        # タイポ（assret_called）した瞬間に例外を投げて保護してくれる
        mock_safe.assret_called_with()  # type: ignore[attr-defined]

    # assert_called_with()
    # 最後に実行された際の引数が「期待値と厳密に一致するか」を検証する
    mock_service.execute_logic(100, mode="fast")

    # 最後に呼ばれた引数と完全一致すればパス
    mock_service.execute_logic.assert_called_with(100, mode="fast")

    # 引数が異なれば当然 AssertionError になる
    with pytest.raises(AssertionError):
        mock_service.execute_logic.assert_called_with(100, mode="safe")


# =====================================================================
# 2. 非同期ジェネレータの評価ルール（anext と await）
# =====================================================================


async def sample_async_generator() -> AsyncGenerator[str, None]:
    """暗号化バッチ処理などを想定した非同期ジェネレータ"""
    yield "first_chunk"
    yield "second_chunk"


@pytest.mark.asyncio
async def test_async_generator_evaluation_rule() -> None:
    """anext()単体では待機可能オブジェクトを返すだけで、評価には await が必須な仕様を検証"""
    gen = sample_async_generator()

    # anext(gen) 単体の挙動
    # anext() 自体はコルーチン（待機可能オブジェクト）を返すため、この時点ではまだ "first_chunk" という値は取り出せない
    coroutine_object = anext(gen)
    assert asyncio.iscoroutine(coroutine_object) is True

    # await anext(gen) による値の評価
    # 実際の値を引き出して変数に格納するには、必ず await キーワードを付与する必要がある
    first_value = await coroutine_object
    assert first_value == "first_chunk"

    # 2回目の値も await を付与して取り出す
    second_value = await anext(gen)
    assert second_value == "second_chunk"

    # これ以上要素がない場合は StopAsyncIteration 例外が発生する
    with pytest.raises(StopAsyncIteration):
        await anext(gen)


# =====================================================================
# 3. ファイル操作の境界条件（shutil, TemporaryDirectory）
# =====================================================================


def test_shutil_and_tempfile_boundary_conditions() -> None:
    """shutil.copyfile におけるディレクトリ指定エラーと同一ファイルエラー、および一時フォルダの検証"""

    # tempfile.TemporaryDirectory を活用した安全なファイル環境の構築
    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, "source.txt")
        dst_dir = os.path.join(tmpdir, "backup_dir")

        os.makedirs(dst_dir)
        with open(src_file, "w", encoding="utf-8") as f:
            f.write("important data")

        # shutil.copyfile(src, dst) のディレクトリ制限
        # 第2引数の dst に「ファイル名を含まない既存のディレクトリパス」を指定すると、IsADirectoryError が発生する
        # ※shutil.copy() はディレクトリ指定が可能だが、copyfile() は不可という超重要ひっかけ問題
        with pytest.raises(IsADirectoryError):
            shutil.copyfile(src_file, dst_dir)

        # shutil.SameFileError
        # コピー元（src）とコピー先（dst）が、システム上で全く同一のファイルを指している場合、
        # 自分自身で上書きして破損するのを防ぐために SameFileError を発生させる仕様
        with pytest.raises(shutil.SameFileError):
            shutil.copyfile(src_file, src_file)


def test_patch_context_manager_and_creation() -> None:
    """patchの有効範囲の限定性と、create=Trueによる新規モック生成の仕様検証"""

    # テスト用に、一時的なターゲット（ダミーオブジェクト）を用意
    class SystemConfig:
        version = "1.0.0"

    config = SystemConfig()

    # コンテキストマネージャーとしての patch の範囲限定性
    # with ブロックの内部だけで、config.version が "9.9.9" にすり替わります
    with patch.object(config, "version", "9.9.9"):
        assert config.version == "9.9.9"  # ブロック内ではパッチが有効

    # with ブロックを離脱した瞬間、自動的に元の値へ完全に復元される
    assert config.version == "1.0.0"

    # patch に create=True を指定する効果
    # 元のオブジェクトに存在しない属性（secret_key）であっても、
    # create=True をつければ例外（AttributeError）にならず、新規にモックを生成して配置できる
    with patch.object(config, "secret_key", "mocked_key", create=True):
        assert config.secret_key == "mocked_key"

    # もちろん、with を抜ければ存在しない状態（AttributeError）に戻る
    with pytest.raises(AttributeError):
        _ = config.secret_key
