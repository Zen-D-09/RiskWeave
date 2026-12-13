#!/bin/bash
# Install only in this checkout. Requires uv, Python 3.12, Node 22, pnpm and npm.
set -euo pipefail
cd "$(dirname "$0")"
root="${RISKWEAVE_HOME:-$PWD/runtime}"
mkdir -p "$root"
root="$(cd "$root" && pwd)"
fetch_tree() {
    local repo="$1" rev="$2" dest="$3"
    if [[ ! -d "$dest" ]]; then
        local temp
        temp="$(mktemp -d "$root/.source.XXXXXX")"
        curl --retry 3 -fsSL "https://codeload.github.com/$repo/tar.gz/$rev" | tar -xz --strip-components=1 -C "$temp"
        mv "$temp" "$dest"
    fi
}
fetch_tree shy3130/tick-stock-panel 099758e2b1b70f65fb426d3838faf2fb9ba3875f "$root/panel"
fetch_tree tradermonty/claude-trading-skills 60eebfb7322648413b850d28ba223511ce2936ad "$root/skills"
cmp levels.py "$root/panel/backend/app/indicators/levels.py"
cmp position_sizer.py "$root/skills/skills/position-sizer/scripts/position_sizer.py"
(cd "$root/panel/backend" && uv sync --python 3.12 --frozen --no-dev)
(cd "$root/skills" && uv sync --python 3.12 --frozen --extra dev --extra ci)
(cd "$root/panel/frontend" && pnpm install --frozen-lockfile --ignore-scripts && npm run build)
mkdir -p "$root/research/.agents"
if [[ ! -e "$root/research/.agents/skills" ]]; then
    ln -s ../../skills/skills "$root/research/.agents/skills"
fi
# Optional local inference client. This does not install or launch a model.
if [[ ! -e "$root/model-env/bin/python" ]]; then uv venv --python 3.12 "$root/model-env"; fi
uv pip install --python "$root/model-env/bin/python" lmstudio==1.5.0
echo "To start: bash start.sh"
