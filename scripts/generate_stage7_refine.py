"""Prepare refinement stage instructions (placeholder)."""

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
    run_cli,
    standard_parser,
)

STEP_NAME = "generate_stage7_refine"


def main() -> None:
    parser = standard_parser(STEP_NAME, "Generate placeholder refinement plan.")
    parser.add_argument(
        "--out",
        default=str(RESULTS_DIR / "step_stage7_refine.csv"),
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

    rows = [{"job_id": row_toggle["job_id"], "refine_plan": "pending"} for row_toggle in master_rows]
    csv_write(output_path, rows, fieldnames=["job_id", "refine_plan"])

    log_done(
        STEP_NAME,
        stats={"rows": len(rows), "written": 1},
        elapsed=timer.elapsed(),
        log_path=log_path,
    )


if __name__ == "__main__":
    run_cli(main)
