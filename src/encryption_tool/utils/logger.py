import logging
from datetime import datetime
from pathlib import Path


def setup_logger() -> None:
    """ロガーの初期設定（ログディレクトリの自動作成とファイル・コンソール出力の設定）"""
    log_directory = Path("logs")
    log_directory.mkdir(parents=True, exist_ok=True)

    log_file = log_directory / f"app_{datetime.now().strftime('%Y%m%d')}.log"

    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s [%(levelname)s] %(name)s:%(lineno)d - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.FileHandler(log_file, "a", "utf-8"),
            logging.StreamHandler(),  # コンソールにも出力
        ],
    )
    logging.info("ロガーを初期化しました.")


def get_logger(name: str) -> logging.Logger:
    """各モジュールで個別ロガーを取得するための関数"""
    return logging.getLogger(name)
