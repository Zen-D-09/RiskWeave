"""Isolated numerical routines using the Skill environment. No orders or remote calls."""

import sys, json

if __name__ == "__main__":
    folder, key = sys.argv[1:]
    sys.path.insert(0, folder)
    rows = json.load(sys.stdin)
    if key == "technical-analyst":
        from weekly_price_action import (
            build_sorted_daily_series,
            run_weekly_price_action,
        )

        series = build_sorted_daily_series(rows)
        result = {
            side: run_weekly_price_action(series, side, rows[-1]["date"])
            for side in ["CROWDED_LONG", "CROWDED_SHORT"]
        }
    elif key == "downtrend-duration-analyzer":
        import pandas as pd
        from analyze_downtrends import detect_peaks_troughs, find_downtrends

        if len(rows) < 41:
            raise ValueError("至少需要 41 根日线")
        frame = pd.DataFrame(rows)
        result = find_downtrends(frame, *detect_peaks_troughs(frame))
    else:
        raise ValueError("Unknown routine")
    print(json.dumps(result, default=str, allow_nan=False))
