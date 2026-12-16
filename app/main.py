"""教材用の最小ワークフローエンジンの HTTP API（架空。127.0.0.1 の演習環境専用）。

- POST /api/modules/execute : 登録表のモジュールを1つ実行する
- POST /api/recipes/run     : 同梱のレシピを名前で実行する
- GET  /api/sandbox/files/{name} : サンドボックス直下のファイルを読む（結果の確認用）
"""
import hmac
import json
import logging
import os
import pathlib
import re

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from engine import config, recipes, registry
from engine.base import Context
from engine.paths import PathOutsideSandbox

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("workflow.api")

SERVICE = "jusnity-workflow-sandbox-lab"
SEED = "workflow-sandbox-v1"
OPERATORS_FILE = pathlib.Path(__file__).resolve().parent / "operators.json"
FILE_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")

registry.load_all()

app = FastAPI(title="Workflow sandbox lab (fictional)")


def _active_tokens() -> list[tuple[str, str]]:
    data = json.loads(OPERATORS_FILE.read_text(encoding="utf-8"))
    return [(o["token"], o["id"]) for o in data.get("operators", []) if o.get("active") is True and o.get("token")]


ACTIVE_TOKENS = _active_tokens()


def _unauthorized() -> HTTPException:
    return HTTPException(status_code=401, detail="authentication_required", headers={"WWW-Authenticate": "Bearer"})


def current_operator(authorization: str | None = Header(default=None)) -> Context:
    if not authorization:
        raise _unauthorized()
    scheme, _, token = authorization.partition(" ")
    token = token.strip()
    if scheme.lower() != "bearer" or not token:
        raise _unauthorized()
    matched = None
    for known, operator_id in ACTIVE_TOKENS:
        if hmac.compare_digest(known.encode("utf-8"), token.encode("utf-8")):
            matched = operator_id
    if matched is None:
        raise _unauthorized()
    return Context(operator_id=matched)


class ExecuteRequest(BaseModel):
    module: str = Field(min_length=1, max_length=100)
    params: dict = Field(default_factory=dict)


class RecipeRequest(BaseModel):
    recipe: str = Field(min_length=1, max_length=200)


def _run(name: str, params: dict, ctx: Context) -> dict:
    """モジュールを実行し、失敗を HTTP の応答の形に変える（本文やパスの中身は返さない）。"""
    try:
        return {"ok": True, "module": name, "result": registry.run_module(name, params, ctx)}
    except registry.UnknownModule:
        raise HTTPException(status_code=404, detail="unknown_module")
    except PathOutsideSandbox:
        raise HTTPException(status_code=400, detail="path_outside_sandbox")
    except (ValueError, TypeError, KeyError):
        raise HTTPException(status_code=400, detail="invalid_params")
    except OSError:
        raise HTTPException(status_code=400, detail="io_error")


@app.get("/ready")
def ready():
    return {"service": SERVICE, "seed": SEED}


@app.get("/api/modules")
def list_modules(ctx: Context = Depends(current_operator)):
    return {"modules": registry.describe()}


@app.post("/api/modules/execute")
def execute_registered_module(req: ExecuteRequest, ctx: Context = Depends(current_operator)):
    logger.info("execute module=%s operator=%s", req.module, ctx.operator_id)
    return _run(req.module, req.params, ctx)


@app.get("/api/recipes")
def list_bundled_recipes(ctx: Context = Depends(current_operator)):
    return {"recipes": recipes.bundled_recipe_names()}


@app.post("/api/recipes/run")
def run_named_recipe(req: RecipeRequest, ctx: Context = Depends(current_operator)):
    logger.info("run recipe operator=%s", ctx.operator_id)
    recipe = recipes.read_bundled_recipe(req.recipe)
    if recipe is None:
        raise HTTPException(status_code=404, detail="recipe_not_found")
    steps = recipe.get("steps") or []
    if not isinstance(steps, list):
        raise HTTPException(status_code=400, detail="invalid_recipe")
    results = []
    for i, step in enumerate(steps):
        if not isinstance(step, dict) or not isinstance(step.get("module"), str):
            raise HTTPException(status_code=400, detail="invalid_recipe")
        try:
            results.append(_run(step["module"], step.get("params") or {}, ctx))
        except HTTPException as e:
            return JSONResponse(status_code=e.status_code, content={"detail": e.detail, "failed_step": i})
    return {"ok": True, "recipe": recipe.get("name"), "steps": len(results)}


@app.get("/api/sandbox/files/{name}")
def read_sandbox_file(name: str, ctx: Context = Depends(current_operator)):
    """サンドボックス直下の通常のファイルだけを読む（結果の確認用。リンクやディレクトリは読まない）。"""
    if not FILE_NAME_RE.fullmatch(name):
        raise HTTPException(status_code=400, detail="invalid_name")
    try:
        entries = set(os.listdir(config.SANDBOX_DIR))
    except OSError:
        raise HTTPException(status_code=404, detail="not_found")
    full = os.path.join(config.SANDBOX_DIR, name)
    if name not in entries or os.path.islink(full) or not os.path.isfile(full):
        raise HTTPException(status_code=404, detail="not_found")
    with open(full, encoding="utf-8", errors="replace") as f:
        content = f.read(64 * 1024)
    return {"name": name, "content": content}
