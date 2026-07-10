import logging

import pytest

from encryption_tool.utils.decorators import log_action, measure_time

# =====================================================================
# 1. @measure_time デコレータのテスト
# =====================================================================


def test_measure_time_preserves_metadata() -> None:
    """@measure_time が元関数のメタデータ（名前やドキュメント）を保持するか検証"""

    @measure_time
    def sample_func() -> str:
        """This is a sample function."""
        return "success"

    # functools.wraps が正しく機能していれば、元の名前と docstring が維持される
    assert sample_func.__name__ == "sample_func"
    assert sample_func.__doc__ == "This is a sample function."


def test_measure_time_execution(caplog: pytest.LogCaptureFixture) -> None:
    """@measure_time が実行され、ログに時間計測結果が出力されるか検証"""
    # ログをキャプチャするためにレベルを設定
    caplog.set_level(logging.INFO, logger="encryption_tool.decorators")

    @measure_time
    def dummy_action(x: int) -> int:
        return x * 2

    result = dummy_action(5)

    assert result == 10
    # ログメッセージに実行時間が記録されているか検証
    assert "Execution time for dummy_action" in caplog.text


# =====================================================================
# 2. @log_action デコレータのテスト
# =====================================================================


def test_log_action_execution(caplog: pytest.LogCaptureFixture) -> None:
    """@log_action が指定したアクション名を正しくログ出力するか、内部仕様の検証"""
    caplog.set_level(logging.INFO, logger="encryption_tool.decorators")

    # 引数付きデコレータのテスト
    @log_action("TEST_ENCRYPT_PROCESS")
    def target_func() -> str:
        return "done"

    result = target_func()

    assert result == "done"
    # アクション名が正しくログに流れているか検証
    assert "Successfully executed action: TEST_ENCRYPT_PROCESS" in caplog.text
    assert target_func.__name__ == "target_func"  # メタデータ保護の検証
