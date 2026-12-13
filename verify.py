"""Run with the skills virtual environment while the local app is running."""

import json, os, urllib.request, urllib.error
import csv, io, math, datetime

base = "http://127.0.0.1:" + os.environ.get("RW_PORT", "18963")


def call(url, p=None):
    body = json.dumps(p).encode() if p is not None else None
    with urllib.request.urlopen(
        urllib.request.Request(
            base + url,
            body,
            headers={"Origin": base, "Content-Type": "application/json", "X-RW": "1"},
        ),
        timeout=180,
    ) as f:
        return f.read()


assert json.loads(call("/health"))["status"] == "ok"
c = json.loads(call("/riskweave/catalog"))
assert len(c["skills"]) == 81 and len(c["flows"]) == 14
for name in c["skills"]:
    raw = call("/riskweave/doc?skill=" + name).decode()
    assert raw.startswith("---") and len(raw) > 100
print("81 Skill documents available.", flush=True)
buf = io.StringIO()
lines = csv.writer(buf)
lines.writerow(["date", "open", "high", "low", "close", "volume"])
for i in range(60):
    price = round(50 + math.sin(i / 3) + i / 20, 2)
    lines.writerow(
        [
            datetime.date(2025, 1, 1) + datetime.timedelta(days=i),
            price,
            price + 1,
            price - 1,
            price,
            100,
        ]
    )
t = dict(symbol="000001.SZ", cash=100000, risk=1, lot=100, data=buf.getvalue())
d = json.loads(call("/riskweave/trial", t))
assert [x["shares"] for x in d["cases"]] == [300, 200]
assert json.loads(call("/riskweave/history/" + d["id"])) == d
for change in [
    dict(risk=-1),
    dict(data="bad"),
    dict(data=t["data"] + t["data"].splitlines()[-1]),
    dict(lot=0),
]:
    try:
        call("/riskweave/trial", dict(t, **change))
    except urllib.error.HTTPError as e:
        assert e.code == 422
    else:
        raise AssertionError("Invalid input accepted")
print("CSV, history and invalid input checks passed.", flush=True)
for flow in c["flows"]:
    for v in ["required-only", "full-path"]:
        r = json.loads(call("/riskweave/replay/" + flow + "/" + v, {}))
        assert (
            r["flow"] == flow and r["variant"] == v and "manifest.yaml" in r["reports"]
        )
        print(flow, v, "OK", flush=True)
