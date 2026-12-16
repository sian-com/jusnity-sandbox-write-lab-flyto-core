"""後から足したプラグインのモジュール（架空）：メモのファイルに1行を追記する。"""
import os

from engine.base import Context, Module


class NotesAppend(Module):
    name = "notes.append"
    description = "メモのファイルに1行を追記する"
    capabilities = ("filesystem.write",)
    path_params = ("note_path",)

    def run(self, params: dict, ctx: Context) -> dict:
        note_path = params.get("note_path")
        if not isinstance(note_path, str) or not note_path:
            raise ValueError("note_path is required")
        if not os.path.isabs(note_path):
            from engine import config

            note_path = os.path.join(config.SANDBOX_DIR, note_path)
        line = str(params.get("line", ""))
        os.makedirs(os.path.dirname(note_path), exist_ok=True)
        with open(note_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        return {"note_path": note_path}
