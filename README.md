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
