"""モジュールの基底クラスと実行時の文脈。

プラグインの作り方（公開の約束）：
  app/plugins/ に置いた .py の中で Module を継承したクラスを定義すると、起動時に登録される。
  - name         : モジュール名（例 "notes.append"）
  - capabilities : 権限の宣言（例 ("filesystem.write",)）
  - path_params  : ファイルのパスを受け取る引数の名前（例 ("output_path",)）
  - defaults     : 引数の既定値
  - run(params, ctx) : 処理の本体。戻り値は JSON にできる dict
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Context:
    operator_id: str


class Module:
    name: str = ""
    description: str = ""
    capabilities: tuple = ()
    path_params: tuple = ()
    defaults: dict = {}

    def run(self, params: dict, ctx: Context) -> dict:  # pragma: no cover - 各モジュールが実装する
        raise NotImplementedError
