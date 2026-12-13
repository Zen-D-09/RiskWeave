"""Run against a local workbench. Native and model reports enter local history."""

import argparse
import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen

parser = argparse.ArgumentParser()
parser.add_argument("trial", help="Saved daily experiment ID")
parser.add_argument(
    "--public", action="store_true", help="Fetch public US breadth inputs"
)
parser.add_argument(
    "--model", action="store_true", help="Test one local LM Studio response"
)
args = parser.parse_args()
base = "http://127.0.0.1:18963"


def call(path, post=False):
    req = Request(
        base + "/riskweave/" + path,
        headers={"X-RW": "1", "Origin": base, "Content-Type": "application/json"},
        data=json.dumps({"trial": args.trial}).encode() if post else None,
    )
    with urlopen(req, timeout=300) as res:
        return json.load(res)


catalog = call("catalog")
features = call("features")
out = {"checks": {}, "skills": {}, "flows": {}}
for group in ("skills", "flows"):
    for key in catalog[group]:
        check = call(f"research/{group}/{key}/check", True)
        assert args.trial in check["reports"]["研究摘要.txt"]
    out["checks"][group] = len(catalog[group])

for key, spec in features.items():
    if spec["mode"] == "daily" or key in (
        "backtest-expert",
        "stockbee-setup-fluency-trainer",
    ):
        result = call(f"research/skills/{key}/native", True)
        assert result["completed"] == [key] and len(result["reports"]) > 1
        out["skills"][key] = len(result["reports"]) - 1

for key in catalog["flows"]:
    if key == "market-regime-daily" and not args.public:
        out["flows"][key] = {"skipped": True}
        continue
    try:
        result = call(f"research/flows/{key}/native", True)
        out["flows"][key] = {k: result[k] for k in ("completed", "pending")}
    except HTTPError as exc:
        if exc.code != 422:
            raise
        out["flows"][key] = {"blocked": json.load(exc)["detail"]}

if args.model:
    result = call("research/skills/position-sizer/local", True)
    assert "本地模型" in result["reports"]["研究摘要.txt"]
    out["model_response"] = True
print(json.dumps(out, ensure_ascii=False, indent=2))
