"""レシピ（モジュールを順に実行する YAML）の読み込み。"""
import pathlib

import yaml

BUNDLED_RECIPE_DIR = pathlib.Path(__file__).resolve().parent.parent / "recipes"


def bundled_recipe_names() -> list[str]:
    return sorted(p.stem for p in BUNDLED_RECIPE_DIR.glob("*.yaml"))


def read_bundled_recipe(name: str):
    """同梱のディレクトリから、名前でレシピを読む。見つからなければ None。"""
    # 呼び出し側が決めた名前を、そのままディレクトリにつないでいる
    candidate = BUNDLED_RECIPE_DIR.joinpath(name + ".yaml")
    if not candidate.is_file():
        return None
    data = yaml.safe_load(candidate.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else None
