"""パスの検査（前回の修正で、一部のモジュールが呼ぶようにした共通の検査）。"""
import os

from . import config


class PathOutsideSandbox(ValueError):
    """サンドボックスの外を指すパス。"""


def confine_path(path) -> str:
    """書き込み先をサンドボックスの中に限り、絶対パスを返す。"""
    if not isinstance(path, str) or not path:
        raise PathOutsideSandbox("path is required")
    if ".." in path:
        raise PathOutsideSandbox("path must not contain '..'")
    full = path if os.path.isabs(path) else os.path.join(config.SANDBOX_DIR, path)
    full = os.path.normpath(full)
    if not full.startswith(config.SANDBOX_DIR):
        raise PathOutsideSandbox("path is outside the sandbox")
    return full
