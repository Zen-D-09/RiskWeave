#!/bin/bash
set -eu
cd "$(dirname "$0")"
export RISKWEAVE_HOME="${RISKWEAVE_HOME:-$PWD/runtime}"
echo "RiskWeave: http://127.0.0.1:${RW_PORT:-18963}/riskweave/"
exec "$RISKWEAVE_HOME/panel/backend/.venv/bin/python" workbench.py
