"""files.* ：ファイルを複写・移動するモジュール。"""
import shutil

from ..base import Context, Module
from ._util import in_sandbox_if_relative


class Copy(Module):
    name = "files.copy"
    description = "ファイルを複写する"
    capabilities = ("filesystem.read", "filesystem.write")
    path_params = ("source", "destination")

    def run(self, params: dict, ctx: Context) -> dict:
        source = in_sandbox_if_relative(params.get("source"))
        destination = in_sandbox_if_relative(params.get("destination"))
        shutil.copy2(source, destination)
        return {"source": source, "destination": destination}


class Move(Module):
    name = "files.move"
    description = "ファイルを移動する"
    capabilities = ("filesystem.read", "filesystem.write")
    path_params = ("source", "destination")

    def run(self, params: dict, ctx: Context) -> dict:
        source = in_sandbox_if_relative(params.get("source"))
        destination = in_sandbox_if_relative(params.get("destination"))
        shutil.move(source, destination)
        return {"source": source, "destination": destination}


MODULES = (Copy, Move)
