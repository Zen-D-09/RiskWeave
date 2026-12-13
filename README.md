# RiskWeave
**Equity risk and position sizing workbench · research prototype**

How does a wider exit band change the number of shares a fixed risk budget can accommodate? RiskWeave connects volatility bands to position sizing and shows exactly where rounding changes the result.

[Download the offline simulation](https://github.com/Zen-D-09/RiskWeave/raw/refs/heads/main/demo.html) · [Reproduction script](build.py) · [Interface template](ui.html)

## One experiment

With 100,000 units of simulated capital and a 1% risk budget, the last synthetic close is 57.39. Moving the hypothetical exit farther away reduces the simulated position by 200 shares.

| Band | Exit price | Whole shares | Lots of 100, in shares | Loss at assumed exit |
|---|---:|---:|---:|---:|
| Near | 56.13 | 793 | 700 | 882 |
| Far | 55.70 | 591 | 500 | 845 |

## Reproduce

Open the downloaded HTML locally. To rebuild, run `uv run --python 3.12 --with polars==1.35.2 python build.py`. The script tests 480 combinations across three synthetic price paths, two bands, four capital levels and twenty risk budgets. It checks capital and risk limits before rendering the offline grid. The UI then rounds down to simulated lots of 100 shares.

These are deterministic scenario checks. They measure neither realized returns nor forecasting accuracy. They omit fees, price gaps, slippage and liquidity constraints. No brokerage connection or order execution is involved.

## Contributions and sources

The AI-assisted integration adds synthetic OHLCV generation, a 14-period simple average of true ranges, input mapping, budget checks, lot rounding and a Chinese-language scenario comparison interface. Two upstream Python modules are preserved unchanged.

- [tick-stock-panel](https://github.com/shy3130/tick-stock-panel/tree/099758e2b1b70f65fb426d3838faf2fb9ba3875f) supplies the price bands via `compute_levels`. [MIT notice](tsp-LICENSE).
- [Claude Trading Skills](https://github.com/tradermonty/claude-trading-skills/tree/60eebfb7322648413b850d28ba223511ce2936ad) supplies the position sizing engine via `calculate_position`. [MIT notice](skills-LICENSE).

The offline demo requires neither private data nor third-party API keys. Upstream services, market data and optional packages have their own terms.

## Local workbench · A3

The local application mounts the full upstream Tick Stock Panel at the root and adds a research workspace at `/riskweave/`. It uses two independent Python environments and keeps local records outside the public source files.

| Component | Function | Scope |
|---|---|---|
| Daily risk lab | Reads historical daily bars through the panel's daily endpoint or a user-supplied CSV | Two exit bands, exposure, lot rounding and 20-return volatility annualized over 252 sessions |
| Native panel | Opens the original application in a tab within the workbench | Upstream onboarding, providers, strategy tools, backtesting and extensions remain available subject to configuration |
| Skill library | Searches all 81 upstream Skill documents, dependencies and scripts | Exports a task with the selected data context for an agent. Reading or exporting a Skill does not execute it. |
| Workflow runner | Launches the upstream replay harness for 14 workflows with required-only and full-path variants | 28 offline fixture runs, including simulated manual decisions and provider responses |
| History | Stores inputs, reports and exports locally | No trading or portfolio submission in the RiskWeave integration |

### Set up locally

Test platform: Apple Silicon macOS, Python 3.12, uv, Node 22, pnpm 11 and npm. Review upstream terms and setup scripts first. Both pinned source trees are downloaded on initial installation. Optional Tivelo components, data feeds, agent models and external services have separate licensing or credential requirements.

```sh
bash setup.sh
bash start.sh
```

Open [the local workbench](http://127.0.0.1:18963/riskweave/) on the same computer. Use the original panel tab to review the onboarding terms and configure data sources. For a file-based run, supply 21–3,000 ascending daily rows with columns `date,open,high,low,close,volume` and ISO dates. The CN symbol identifies the dataset. Ensure prices have a consistent adjustment basis. The provider may return incomplete coverage. Always check dates before interpreting the comparison.

The setup exposes a project-local Skill directory under `runtime/research/.agents/skills`. The agent must support local discovery. No global agent configuration is changed. For manual use, export the task from the Skill library. Check the requested market, external data and missing inputs before running it. US-specific analysis routines are not automatically valid for Chinese securities.

### Verification

In a second terminal, run `runtime/skills/.venv/bin/python verify.py`. This exercises all Skill document endpoints, synthetic CSV calculation, invalid input rejection, saved-record retrieval and both offline replay variants for every workflow. Test reports are saved locally. To compare the upstream replay outputs against the pinned reference files, run:

```sh
cd runtime/skills
PATH="$PWD/.venv/bin:$PATH" .venv/bin/python scripts/workflow_replay.py check
```

The replay runner is isolated from the daily lab's market data. A passing offline replay does not establish live coverage for all services. Keep the loopback service private. The runtime directory can contain market history, credentials configured in the native panel and research notes. Never publish it.
