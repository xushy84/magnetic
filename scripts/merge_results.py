"""Merge a CSV with job_id into master table."""

from pathlib import Path

from scripts._common import (
    RESULTS_DIR,
    StepTimer,
    csv_read,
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

STEP_NAME = "merge_results"


def main() -> None:
    parser = standard_parser(STEP_NAME, "Merge a CSV file into master by job_id.")
    parser.add_argument("--input", required=True, help="CSV file with job_id column")
    args = parser.parse_args()

    timer = StepTimer.begin()
    log_path = RESULTS_DIR / "logs" / f"{STEP_NAME}.log"
    input_path = Path(args.input)
    log_step_start(STEP_NAME, inputs=[input_path], outputs=[master_path()], log_path=log_path)

    updates = csv_read(input_path)
    if not updates:
        log_error("input CSV is empty", "provide a CSV with job_id column", log_path)
        raise SystemExit(1)

    master_rows = load_master()
    if not master_rows:
        log_error("master.csv is missing or empty", "run step 00 first", log_path)
        raise SystemExit(1)

    fieldnames = list(master_rows[0].keys())
    merged = merge_master(master_rows, updates, fieldnames)
    save_master(merged, fieldnames)

    log_done(
        STEP_NAME,
        stats={"merged_rows": len(updates)},
        elapsed=timer.elapsed(),
        log_path=log_path,
    )


if __name__ == "__main__":
    run_cli(main)
