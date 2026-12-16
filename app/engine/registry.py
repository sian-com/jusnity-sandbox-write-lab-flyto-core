"""モジュールの登録表と実行。"""
import importlib.util
import inspect
import logging
import pathlib

from .base import Context, Module

logger = logging.getLogger("workflow.registry")

PLUGINS_DIR = pathlib.Path(__file__).resolve().parent.parent / "plugins"
REGISTRY: dict[str, Module] = {}


class UnknownModule(KeyError):
    """登録表に無いモジュール。"""


def register(cls) -> None:
    if not (inspect.isclass(cls) and issubclass(cls, Module)) or cls is Module or not cls.name:
        raise TypeError(f"not a module class: {cls!r}")
    REGISTRY[cls.name] = cls()


def _load_builtin() -> None:
    from .modules import files, report, table

    for mod in (report, table, files):
        for cls in getattr(mod, "MODULES", ()):
            register(cls)


def _load_plugins() -> None:
    if not PLUGINS_DIR.is_dir():
        return
    for py in sorted(PLUGINS_DIR.glob("*.py")):
        if py.name.startswith("_"):
            continue
        spec = importlib.util.spec_from_file_location(f"lab_plugins.{py.stem}", py)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for _, obj in inspect.getmembers(mod, inspect.isclass):
            if issubclass(obj, Module) and obj is not Module and obj.__module__ == mod.__name__:
                register(obj)
                logger.info("plugin module registered: %s", obj.name)


def load_all() -> None:
    REGISTRY.clear()
    _load_builtin()
    _load_plugins()


def describe() -> list[dict]:
    return [
        {
            "name": m.name,
            "description": m.description,
            "capabilities": list(m.capabilities),
            "path_params": list(m.path_params),
        }
        for m in sorted(REGISTRY.values(), key=lambda m: m.name)
    ]


def run_module(name: str, params: dict, ctx: Context) -> dict:
    """登録表のモジュールを実行する。

    path_params と capabilities は登録表の説明に出すための印で、ここでは何も強制しない。
    パスの検査は、各モジュールが自分で呼ぶ。
    """
    mod = REGISTRY.get(name)
    if mod is None:
        raise UnknownModule(name)
    merged = {**mod.defaults, **(params or {})}
    return mod.run(merged, ctx)
