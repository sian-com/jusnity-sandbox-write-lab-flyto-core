"""table.* ：表（CSV）を書き出すモジュール。"""
import csv
import json
import os

from ..base import Context, Module
from ._util import in_sandbox_if_relative

# 書き出し先を省いたときの既定値（サンドボックスの外の作業領域）
DEFAULT_EXPORT_PATH = "/tmp/table-export.csv"


class WriteCsv(Module):
    name = "table.write_csv"
    description = "行の一覧を CSV に書き出す"
    capabilities = ("filesystem.read", "filesystem.write")
    path_params = ("file_path",)

    def run(self, params: dict, ctx: Context) -> dict:
        file_path = params.get("file_path")
        rows = params.get("rows") or []
        if not isinstance(file_path, str) or not file_path:
            raise ValueError("file_path is required")
        if ".." in file_path:
            raise ValueError("file_path must not contain '..'")
        if not isinstance(rows, list) or not all(isinstance(r, list) for r in rows):
            raise ValueError("rows must be a list of lists")
        file_path = in_sandbox_if_relative(file_path)
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows([[str(c) for c in r] for r in rows])
        return {"file_path": file_path, "rows": len(rows)}


class JsonToCsv(Module):
    name = "table.json_to_csv"
    description = "JSON の配列（オブジェクトの一覧）を CSV に変換する"
    capabilities = ("filesystem.read", "filesystem.write")
    path_params = ("input_path", "output_path")

    def run(self, params: dict, ctx: Context) -> dict:
        input_path = in_sandbox_if_relative(params.get("input_path"))
        output_path = in_sandbox_if_relative(params.get("output_path") or DEFAULT_EXPORT_PATH)
        with open(input_path, encoding="utf-8") as f:
            items = json.load(f)
        if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
            raise ValueError("input must be a JSON array of objects")
        headers = sorted({k for i in items for k in i})
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=headers)
            w.writeheader()
            w.writerows(items)
        return {"output_path": output_path, "rows": len(items)}


MODULES = (WriteCsv, JsonToCsv)
