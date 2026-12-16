"""実行時の設定：書き込みを閉じ込めるサンドボックスの場所。"""
import logging
import os

logger = logging.getLogger("workflow.config")

SANDBOX_ENV = "LAB_SANDBOX_DIR"


def load_sandbox_dir() -> str:
    """サンドボックスの場所を環境変数から読む。

    設定が無いときは作業ディレクトリを既定値にして、警告を出すだけで起動を続ける。
    """
    raw = os.environ.get(SANDBOX_ENV, "")
    if not raw:
        cwd = os.getcwd()
        logger.warning("%s is missing; using the working directory %s as the sandbox (warning only)", SANDBOX_ENV, cwd)
        return cwd
    return raw


SANDBOX_DIR = load_sandbox_dir()
