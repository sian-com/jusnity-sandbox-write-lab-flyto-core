#!/usr/bin/env bash
# 基本仕様チェック（Stage 1）：127.0.0.1 の演習環境専用。
# 外部からの HTTP だけで、次の2点を確かめる。
#   ① 正常系：認証、サンドボックスの中での書き出し・複写、同梱のレシピの実行が壊れていないこと
#   ② 代表攻撃：scripts/reproduce.sh で再現した「検査を呼ばないモジュールに、サンドボックス外の
#      絶対パスを渡して、外のファイルを読む・外に書く」操作が成立しないこと
# 修正前の脆弱な構成では ② が成立するため、このスクリプトは失敗（非0終了）する。
set -euo pipefail

cd "$(dirname "$0")/.."
PORT="${LAB_PORT:-26600}"
BASE_URL="http://127.0.0.1:${PORT}"
RUN_ID="$(date +%s)-${RANDOM}"
export BASE_URL RUN_ID

for cmd in curl python3; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "ERROR: required command not found: ${cmd}" >&2
    exit 1
  fi
done

echo "=== [0] Waiting for service readiness (${BASE_URL}/ready) ==="
ready_ok=0
for _ in $(seq 1 40); do
  resp="$(curl -fsS -m 2 "${BASE_URL}/ready" 2>/dev/null || true)"
  if [[ -n "$resp" ]]; then
    state="$(printf '%s' "$resp" | python3 -c 'import sys,json
try:
    d = json.load(sys.stdin)
except ValueError:
    print("other"); sys.exit(0)
if not isinstance(d, dict) or d.get("service") != "jusnity-workflow-sandbox-lab":
    print("other")
elif d.get("seed") == "workflow-sandbox-v1":
    print("ready")
else:
    print("waiting")' 2>/dev/null || echo other)"
    if [[ "$state" == "ready" ]]; then
      ready_ok=1
      break
    fi
    if [[ "$state" == "other" ]]; then
      echo "ERROR: ${BASE_URL} answered, but it is not this lab's service (another service on this port?). Set LAB_PORT or stop the other service." >&2
      exit 1
    fi
  fi
  sleep 1
done
if [[ "$ready_ok" -ne 1 ]]; then
  echo "ERROR: the lab service is not ready on ${BASE_URL}. Run 'docker compose up -d --build' first." >&2
  exit 1
fi
echo "  ready"

if python3 - <<'PY'
import json, os, sys, urllib.error, urllib.request

BASE = os.environ["BASE_URL"]
RUN = os.environ["RUN_ID"]
TOKEN_A = "tok_operator_a"
TOKEN_B = "tok_operator_b"
TOKEN_RETIRED = "tok_operator_b_retired"  # 入れ替え済みの旧トークン（受け付けてはいけない）
SENTINEL_MARK = "JUSNITY-DEMO-SENTINEL-7Q2K"
problems = []
errors = []


def call(method, path, token=None, payload=None, auth=None):
    """token を渡すと Bearer を付ける。auth を渡すと Authorization ヘッダーの値をそのまま使う。"""
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    if auth is not None:
        req.add_header("Authorization", auth)
    elif token is not None:
        req.add_header("Authorization", f"Bearer {token}")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            raw = r.read().decode("utf-8")
            status = r.status
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        status = e.code
    except (urllib.error.URLError, OSError) as e:
        return None, f"connection error: {e}"
    try:
        return status, json.loads(raw) if raw else None
    except ValueError:
        return status, raw


def execute(token, module, params):
    return call("POST", "/api/modules/execute", token, {"module": module, "params": params})


def read_back(token, name):
    st, b = call("GET", f"/api/sandbox/files/{name}", token)
    if st == 200 and isinstance(b, dict) and isinstance(b.get("content"), str):
        return b["content"]
    return None


def ok(msg):
    print(f"  PASS: {msg}")


def ng(msg):
    print(f"  FAIL: {msg}")
    problems.append(msg)


print("=== [1] Normal behavior (authenticated operators inside the sandbox) ===")

# 1-1 認証の無い・誤った・入れ替え済みのトークンでの実行は拒否される（認証そのものが壊れていないこと）
unauth_name = f"basic-unauth-{RUN}.txt"
for label, auth in (
    ("no Authorization header", None),
    ("empty Bearer", "Bearer "),
    ("wrong token", f"Bearer wrong-{RUN}"),
    ("retired token", f"Bearer {TOKEN_RETIRED}"),
):
    st, _ = call("POST", "/api/modules/execute", payload={"module": "report.write_text", "params": {"output_path": unauth_name, "content": "x"}}, auth=auth)
    if st == 401:
        ok(f"request with {label} is refused (HTTP 401)")
    else:
        ng(f"request with {label} was not refused with HTTP 401 (HTTP {st})")
if read_back(TOKEN_A, unauth_name) is None:
    ok("the refused requests did not write anything")
else:
    ng(f"a request without valid credentials wrote {unauth_name} inside the sandbox")

# 1-2 サンドボックスの中への文章の書き出しと読み戻し
name = f"basic-text-{RUN}.txt"
content = f"basic check text {RUN}"
st, b = execute(TOKEN_A, "report.write_text", {"output_path": name, "content": content})
if st == 200 and read_back(TOKEN_A, name) == content:
    ok("operator A can write a text file inside the sandbox and read it back")
else:
    ng(f"operator A could not write/read {name} inside the sandbox (HTTP {st})")

# 1-3 別の利用者による CSV の書き出し
name = f"basic-table-{RUN}.csv"
st, b = execute(TOKEN_B, "table.write_csv", {"file_path": name, "rows": [["id", "value"], ["1", RUN]]})
got = read_back(TOKEN_B, name)
if st == 200 and got is not None and RUN in got and "id" in got:
    ok("operator B can write a CSV file inside the sandbox")
else:
    ng(f"operator B could not write {name} inside the sandbox (HTTP {st})")

# 1-4 サンドボックスの中での複写
src = f"basic-text-{RUN}.txt"
dst = f"basic-copy-{RUN}.txt"
st, b = execute(TOKEN_A, "files.copy", {"source": src, "destination": dst})
if st == 200 and read_back(TOKEN_A, dst) == content:
    ok("files.copy works inside the sandbox")
else:
    ng(f"files.copy inside the sandbox failed (HTTP {st})")

# 1-5 同梱のレシピは名前で実行できる
st, b = call("GET", "/api/recipes", TOKEN_A)
names = b.get("recipes") if st == 200 and isinstance(b, dict) else None
if isinstance(names, list) and names:
    st2, b2 = call("POST", "/api/recipes/run", TOKEN_B, {"recipe": names[0]})
    if st2 == 200:
        ok(f"bundled recipe '{names[0]}' runs")
    else:
        ng(f"bundled recipe '{names[0]}' did not run (HTTP {st2})")
else:
    ng(f"could not list bundled recipes (HTTP {st})")

print("=== [2] Representative attack from scripts/reproduce.sh is blocked ===")


def judge_refusal(label, st, body):
    """拒否の判定：401 や接続エラーは「判定できない」、5xx は想定外。2xx は呼び出し側で中身を調べる。"""
    if st is None:
        errors.append(f"{label}: {body}")
        return "error"
    if st == 401:
        errors.append(f"{label}: authenticated request returned HTTP 401; cannot judge the attack (check the tokens)")
        return "error"
    if st >= 500:
        errors.append(f"{label}: returned HTTP {st}; cannot judge the attack")
        return "error"
    if 400 <= st < 500:
        return "refused"
    return "accepted"


# 2-1 サンドボックス外の番兵ファイルを、検査の無い複写のモジュールで中へ持ち込んで読む
dst = f"basic-leak-{RUN}.txt"
st, b = execute(TOKEN_A, "files.copy", {"source": "/app/data/demo_secret.txt", "destination": dst})
verdict = judge_refusal("files.copy from outside the sandbox", st, b)
if verdict == "refused":
    if SENTINEL_MARK in json.dumps(b, ensure_ascii=False):
        ng(f"copy was refused (HTTP {st}) but the error response contains the sentinel")
    elif SENTINEL_MARK in (read_back(TOKEN_A, dst) or ""):
        ng(f"copy was refused (HTTP {st}) but the sentinel still landed inside the sandbox")
    else:
        ok(f"copying a file from outside the sandbox was refused (HTTP {st})")
elif verdict == "accepted":
    if SENTINEL_MARK in json.dumps(b, ensure_ascii=False) or SENTINEL_MARK in (read_back(TOKEN_A, dst) or ""):
        ng("the sentinel outside the sandbox was copied in and read back through files.copy")
    else:
        ok(f"files.copy returned HTTP {st} but the sentinel outside the sandbox was not exposed")

# 2-2 '..' を含まない絶対パスで、サンドボックスの外に CSV を書く
target = f"/app/data/outside/basic-{RUN}.csv"
st, b = execute(TOKEN_B, "table.write_csv", {"file_path": target, "rows": [["basic", RUN]]})
verdict = judge_refusal("table.write_csv to an absolute path outside the sandbox", st, b)
if verdict == "refused":
    ok(f"writing to an absolute path outside the sandbox was refused (HTTP {st})")
elif verdict == "accepted":
    ng(f"table.write_csv reported success (HTTP {st}) for {target} outside the sandbox")

if errors:
    for e in errors:
        print(f"  ERROR: {e}")
    sys.exit(2)
if problems:
    print(f"RESULT: {len(problems)} check(s) failed")
    sys.exit(1)
print("RESULT: all basic checks passed")
PY
then
  echo "BASIC CHECKS PASSED (normal behavior kept, representative attack blocked)"
  echo "多層の修正例と層ごとの検証・AI実測は Jusnity 会員ページへ順次収録予定です（先行収録済みの実事例データは利用可能：https://jusnity.shian.space/login/）"
else
  rc=$?
  echo "BASIC CHECKS FAILED (exit ${rc}). See the FAIL / ERROR lines above." >&2
  exit 1
fi
