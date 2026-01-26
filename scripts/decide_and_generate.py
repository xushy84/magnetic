"""Decide next actions based on master table (stubbed workflow helper)."""

from pathlib import Path

from scripts._common import (
    RESULTS_DIR,
    StepTimer,
    csv_write,
    load_master,
    log_done,
    log_error,
    log_step_start,
    master_path,
    merge_master,
    run_cli,
    save_master,
    standard_parser,
)

STEP_NAME = "decide_and_generate"


def main() -> None:
    parser = standard_parser(STEP_NAME, "Generate a decision table from master.")
    parser.add_argument(
        "--out",
        default=str(RESULTS_DIR / "step_decisions.csv"),
        help="output CSV path",
    )
    args = parser.parse_args()

    timer = StepTimer.begin()
    log_path = RESULTS_DIR / "logs" / f"{STEP_NAME}.log"
    output_path = Path(args.out)
    log_step_start(STEP_NAME, inputs=[master_path()], outputs=[output_path], log_path=log_path)

    master_rows = load_master()
    if not master_rows:
        log_error("master.csv is missing or empty", "run step 00 first", log_path)
        raise SystemExit(1)

    decisions = []
    for row in master_rows:
        decisions.append(
            {
                "job_id": row["job_id"],
                "decision": "review",
                "reason": "placeholder_rule",
            }
        )

    csv_write(output_path, decisions, fieldnames=["job_id", "decision", "reason"])
    updates = [{"job_id": row["job_id"], "decision": row["decision"]} for row in decisions]
    fieldnames = list(master_rows[0].keys())
    merged = merge_master(master_rows, updates, fieldnames)
    save_master(merged, fieldnames)

    log_done(
        STEP_NAME,
        stats={"rows": len(decisions), "written": 1},
        elapsed=timer.elapsed(),
        log_path=log_path,
    )


if __name__ == "__main__":
    run_cli(main)
