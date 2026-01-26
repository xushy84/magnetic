import argparse
from pathlib import Path
from typing import List

import pandas as pd


def pick_stage_row(group: pd.DataFrame, stage_order: List[str]) -> pd.Series:
    order = {name: idx for idx, name in enumerate(stage_order)}
    scored = group.assign(_priority=group["stage"].map(order).fillna(-1))
    return scored.sort_values("_priority", ascending=False).iloc[0]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--screen", default="results/all_screen_with_multiferroic.csv")
    parser.add_argument("--vasp", default="results/vasp_results.csv")
    parser.add_argument("--out", default="results/merged_results.csv")
    parser.add_argument("--summary-out", default="results/merged_summary.csv")
    parser.add_argument(
        "--stage-order",
        default="stage1_relax,stage2_static,stage3_dos,stage4_band,stage5_soc_001,stage5_soc_010,stage5_soc_100,stage6_berry,stage7_refine",
    )
    args = parser.parse_args()

    stage_order = [s.strip() for s in args.stage_order.split(",") if s.strip()]
    screen_df = pd.read_csv(args.screen)
    vasp_df = pd.read_csv(args.vasp)
    merged = screen_df.merge(vasp_df, on="index", how="left", suffixes=("", "_vasp"))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(args.out, index=False)

    if "stage" in vasp_df.columns:
        summary_rows = (
            vasp_df.groupby("index", as_index=False)
            .apply(lambda g: pick_stage_row(g, stage_order))
            .reset_index(drop=True)
        )
        summary = screen_df.merge(summary_rows, on="index", how="left", suffixes=("", "_vasp"))
        summary.to_csv(args.summary_out, index=False)
        print(f"Wrote {args.summary_out} ({len(summary)} rows)")
    print(f"Wrote {args.out} ({len(merged)} rows)")


if __name__ == "__main__":
    main()
