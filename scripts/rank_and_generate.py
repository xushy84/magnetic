"""Step 02: rank candidates and optionally prepare run directories.

Inputs:
  - results/tables/master.csv
Outputs:
  - results/step02_rank.csv
  - results/tables/master.csv (updates rank_score, rank_order)
Key fields:
  - rank_score, rank_order
"""

from pathlib import Path

import pandas as pd

from scripts._common import (
    RESULTS_DIR,
    StepTimer,
    load_master,
    log_done,
    log_error,
    log_step_start,
    master_path,
    merge_master,
    parse_only_jobs,
    run_cli,
    save_master,
    standard_parser,
)

STEP_NAME = "02_rank_candidates"


def score_row(row: dict) -> float:
    score = 0.0
    if str(row.get("mf_candidate", "")).lower() == "true":
        score += 2.0
    if str(row.get("mf_has_heavy_elem", "")).lower() == "true":
        score += 0.5
    if str(row.get("noncentrosymm", "")).lower() == "true":
        score += 0.5
    nsites = max(1, int(float(row.get("nsites", 1) or 1)))
    score += 1.0 / (1 + 0.02 * nsites)
    return score


def main() -> None:
    parser = standard_parser(STEP_NAME, "Rank candidates and update master table.")
    parser.add_argument("--top", type=int, default=30, help="number of top rows to output")
    parser.add_argument(
        "--out",
        default=str(RESULTS_DIR / "step02_rank.csv"),
        help="output CSV path",
    )
    args = parser.parse_args()

    timer = StepTimer.begin()
    log_path = RESULTS_DIR / "logs" / f"{STEP_NAME}.log"
    output_path = Path(args.out)
    log_step_start(STEP_NAME, inputs=[master_path()], outputs=[output_path, master_path()], log_path=log_path)

    master_rows = load_master()
    if not master_rows:
        log_error("master.csv is missing or empty", "run step 00 first", log_path)
        raise SystemExit(1)

    df = pd.DataFrame(master_rows)
    df["rank_score"] = df.apply(score_row, axis=1)
    df = df.sort_values("rank_score", ascending=False).reset_index(drop=True)
    df["rank_order"] = [str(i + 1) for i in range(len(df))]

    only_jobs = parse_only_jobs(args.only_jobs)
    if only_jobs:
        df = df[df["job_id"].isin(only_jobs)]

    top_df = df.head(args.top)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    top_df.to_csv(output_path, index=False)

    updates = df[["job_id", "rank_score", "rank_order"]].to_dict("records")
    fieldnames = list(df.columns)
    merged = merge_master(master_rows, updates, fieldnames)
    save_master(merged, fieldnames)

    log_done(
        STEP_NAME,
        stats={"rows": len(top_df), "written": 1},
        elapsed=timer.elapsed(),
        log_path=log_path,
    )


if __name__ == "__main__":
    run_cli(main)
