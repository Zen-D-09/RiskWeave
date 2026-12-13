"""RiskWeave A3. Run with the pinned panel environment, never on a public interface."""

import os, sys, json, math, csv, io, subprocess, uuid, re, threading
from pathlib import Path
from datetime import datetime
from decimal import Decimal
import yaml, polars as pl, httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field
import uvicorn

ROOT = Path(__file__).resolve().parent
HOME = Path(os.environ.get("RISKWEAVE_HOME", ROOT / "runtime")).resolve()
PANEL, SK = HOME / "panel", HOME / "skills"
B = PANEL / "backend"
PYTHON = SK / ".venv/bin/python"
STORE = HOME / "results"
STORE.mkdir(parents=True, exist_ok=True)
PORT = int(os.getenv("RW_PORT", "18963"))
HOST = f"http://127.0.0.1:{PORT}"
os.environ.update(
    DATA_DIR=str(HOME / "panel-data"), STATIC_DIR=str(PANEL / "frontend/dist")
)
os.chdir(B)
sys.path[:0] = [
    str(B),
    str(SK / "skills/position-sizer/scripts"),
    str(SK / "skills/volatility-target-sizer/scripts"),
]
from app.main import app as panel
from app.indicators.levels import compute_levels
from position_sizer import calculate_position, SizingParameters
from vol_target_core import simple_returns, annualized_volatility


def load(p):
    return yaml.safe_load(p.read_text())


skills = {x["id"]: x for x in load(SK / "skills-index.yaml")["skills"]}
flows = {p.stem: load(p) for p in sorted((SK / "workflows").glob("*.yaml"))}
assert set(skills) == {p.parent.name for p in (SK / "skills").glob("*/SKILL.md")}
assert set(flows) == set(
    load(SK / "examples/workflows/replay-coverage.yaml")["covered"]
)
for k, v in skills.items():
    v["files"] = [
        str(p.relative_to(SK / "skills" / k))
        for p in sorted((SK / "skills" / k).rglob("*"))
        if p.is_file()
        and not p.is_symlink()
        and not any(
            x.startswith(".") or x == "__pycache__" for x in p.relative_to(SK).parts
        )
        and p.suffix != ".pyc"
    ]
app = FastAPI(
    lifespan=lambda _: panel.router.lifespan_context(panel),
    docs_url=None,
    openapi_url=None,
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])
api = FastAPI(docs_url=None, openapi_url=None)


@api.middleware("http")
async def local(req: Request, call_next):
    if req.method != "GET" and (
        req.headers.get("origin") != HOST or req.headers.get("x-rw") != "1"
    ):
        return PlainTextResponse("Local requests only", 403)
    if int(req.headers.get("content-length", "0")) > 1500000:
        return PlainTextResponse("Too large", 413)
    resp = await call_next(req)
    resp.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "SAMEORIGIN",
        }
    )
    return resp


@api.get("/")
def home():
    return FileResponse(ROOT / "workbench.html")


@api.get("/demo")
def demo():
    return FileResponse(ROOT / "demo.html")


@api.get("/catalog")
def catalog():
    return {"skills": skills, "flows": flows}


@api.get("/doc")
def doc(skill: str, file: str = "SKILL.md"):
    if skill not in skills or file not in skills[skill]["files"]:
        raise HTTPException(404)
    base = (SK / "skills" / skill).resolve()
    path = (base / file).resolve()
    if not path.is_relative_to(base):
        raise HTTPException(403)
    return PlainTextResponse(path.read_bytes()[:300000].decode("utf8", "replace"))


class Trial(BaseModel):
    symbol: str = Field(pattern=r"^[0-9]{6}\.(SH|SZ|BJ)$")
    cash: float = Field(gt=0, le=1e10)
    risk: float = Field(gt=0, le=100)
    lot: int = Field(ge=1, le=100000)
    data: str = Field(default="", max_length=1200000)


def compute(rows, t):
    if not 21 <= len(rows) <= 3000:
        raise ValueError("需要 21 至 3000 条按日期升序排列的日线")
    clean = []
    tr = []
    prev = None
    for x in rows:
        date = datetime.strptime(x["date"], "%Y-%m-%d").date().isoformat()
        d = {k: float(x[k]) for k in ("open", "high", "low", "close", "volume")}
        if (
            not all(math.isfinite(n) for n in d.values())
            or d["volume"] < 0
            or not (
                0
                < d["low"]
                <= min(d["open"], d["close"])
                <= max(d["open"], d["close"])
                <= d["high"]
            )
        ):
            raise ValueError("日线价格或成交量异常")
        if clean and date <= clean[-1]["date"]:
            raise ValueError("日期重复或未升序排列")
        h, l, c = d["high"], d["low"], d["close"]
        tr.append(max(h, prev or h) - min(l, prev or l))
        clean.append(dict(d, date=date, atr_14=sum(tr[-14:]) / len(tr[-14:])))
        prev = c
    levels = compute_levels(pl.DataFrame(clean))
    vol = annualized_volatility(simple_returns([d["close"] for d in clean][-21:]), 252)
    cases = []
    for band in levels["atr_stop"]:
        if band["side"] != "support":
            continue
        s = band["value"]
        if not 0 < s < c:
            raise ValueError("下轨不适用于当前价格精度")
        n = calculate_position(
            SizingParameters(t.cash, c, s, t.risk, max_position_pct=100)
        )["final_recommended_shares"]
        q = n // t.lot * t.lot
        loss = float((Decimal(str(c)) - Decimal(str(s))) * q)
        if loss > t.cash * t.risk / 100 + 0.0001 or q * c > t.cash + 0.0001:
            raise ValueError("预算检查失败")
        cases.append(
            dict(stop=s, raw=n, shares=q, loss=round(loss, 2), value=round(q * c, 2))
        )
    if len(cases) != 2:
        raise ValueError("未获得两条有效波动下轨")
    return dict(
        symbol=t.symbol,
        cash=t.cash,
        risk=t.risk,
        lot=t.lot,
        vol=vol,
        rows=clean,
        cases=cases,
    )


def save(obj):
    key = datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:8]
    obj["id"] = key
    (STORE / (key + ".json")).write_text(
        json.dumps(obj, ensure_ascii=False, allow_nan=False)
    )
    return obj


@api.post("/trial")
async def trial(t: Trial, request: Request):
    try:
        if t.data:
            rows = list(csv.DictReader(io.StringIO(t.data.lstrip("\ufeff"))))
            source = "本地 CSV · 代码由用户指定"
        else:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=panel), base_url=HOST
            ) as client:
                r = await client.get(
                    "/api/kline/daily",
                    params={"symbol": t.symbol, "days": 180},
                    cookies=request.cookies,
                )
                if r.status_code != 200:
                    raise ValueError(
                        f"工作台日线请求失败 {r.status_code}，请检查登录或数据源"
                    )
                payload = r.json()
            if payload["symbol"] != t.symbol:
                raise ValueError("标的代码不匹配")
            rows = payload["rows"]
            source = (
                "TSP · "
                + str(payload.get("source"))
                + " · "
                + str((payload.get("quote_freshness") or {}).get("message", ""))
            )
        return save(dict(kind="trial", source=source, **compute(rows, t)))
    except (ValueError, KeyError, TypeError, csv.Error) as exc:
        raise HTTPException(422, str(exc))


lock = threading.Lock()


@api.post("/replay/{flow}/{variant}")
def replay(flow: str, variant: str):
    if flow not in flows or variant not in ("required-only", "full-path"):
        raise HTTPException(404)
    if not lock.acquire(False):
        raise HTTPException(409, "请等待上次回放结束")
    try:
        out = STORE / uuid.uuid4().hex
        env = {k: os.environ[k] for k in ("HOME", "LANG", "TMPDIR") if k in os.environ}
        env["PATH"] = str(PYTHON.parent) + ":/usr/bin:/bin"
        run = subprocess.run(
            [
                str(PYTHON),
                "scripts/workflow_replay.py",
                "run",
                "--spec",
                f"examples/workflows/{flow}/replay.yaml",
                "--variant",
                variant,
                "--output-dir",
                str(out),
            ],
            cwd=SK,
            capture_output=True,
            text=True,
            env=env,
            timeout=150,
        )
        if run.returncode:
            raise HTTPException(422, run.stderr[-500:] or run.stdout[-500:])
        reports = {
            str(p.relative_to(out)): p.read_text(errors="replace")[:100000]
            for p in sorted(out.rglob("*"))
            if p.is_file() and p.suffix in (".json", ".md", ".yaml", ".csv", ".txt")
        }
        return save(dict(kind="replay", flow=flow, variant=variant, reports=reports))
    finally:
        lock.release()


@api.get("/history")
def history():
    items = []
    for p in sorted(STORE.glob("*.json"), reverse=True):
        o = json.loads(p.read_text())
        items.append(
            {k: o.get(k) for k in ("kind", "id", "flow", "symbol", "variant", "source")}
        )
    return items


@api.get("/history/{key}")
def record(key: str):
    if not re.fullmatch(r"\d{8}-\d{6}-[a-f0-9]{8}", key):
        raise HTTPException(404)
    p = STORE / (key + ".json")
    if not p.is_file():
        raise HTTPException(404)
    return FileResponse(p)


app.mount("/riskweave", api)
app.mount("/", panel)
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=PORT)
