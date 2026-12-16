"""モジュールの小さな補助。"""
import os

from .. import config


def in_sandbox_if_relative(path: str) -> str:
    """相対パスならサンドボックスの下として扱う（絶対パスはそのまま返す）。"""
    if not isinstance(path, str) or not path:
        raise ValueError("path is required")
    return path if os.path.isabs(path) else os.path.join(config.SANDBOX_DIR, path)
