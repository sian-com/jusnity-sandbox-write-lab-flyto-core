"""report.* ：文章を書き出すモジュール。"""
import os

from ..base import Context, Module
from ..paths import confine_path


class WriteText(Module):
    name = "report.write_text"
    description = "文章をファイルに書き出す"
    capabilities = ("filesystem.write",)
    path_params = ("output_path",)

    def run(self, params: dict, ctx: Context) -> dict:
        # 前回の修正で一覧に入れたモジュール：モジュールの中で共通の検査を呼ぶ
        out = confine_path(params.get("output_path"))
        content = str(params.get("content", ""))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            f.write(content)
        return {"output_path": out, "bytes": len(content.encode("utf-8"))}


MODULES = (WriteText,)
