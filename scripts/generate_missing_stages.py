"""Report missing stage directories under runs/."""

from pathlib import Path

from scripts._common import (
    RESULTS_DIR,
    RUNS_DIR,
    StepTimer,
    csv_write,
    iter_job_dirs,
    load_master,
    log_done,
    log_error,
    log_step_start,
    master_path,
    parse_only_jobs,
    run_cli,
    standard_parser,
)

STEP_NAME = "generate_missing_stages"
EXPECTED_STAGES = ["stage1_relax", "stage2_static"]


def main() -> None:
    parser = standard_parser(STEP_NAME, "Report missing stage directories for jobs.")
    parser.add_argument(
        "--out",
        default=str(RESULTS_DIR / "step_missing_stages.csv"),
        help="output CSV path",
    )
    parser.add_argument("--runs-dir", default=str(RUNS_DIR), help="runs directory")
    args = parser.parse_args()

    timer = StepTimer.begin()
    log_path = RESULTS_DIR / "logs" / f"{STEP_NAME}.log"
    output_path = Path(args.out)
    log_step_start(STEP_NAME, inputs=[Path(args.runs_dir), master_path()], outputs=[output_path], log_path=log_path)

    master_rows = load_master()
    if not master_rows:
        log_error("master.csv is missing or empty", "run step 00 first", log_path)
        raise SystemExit(1)

    only_jobs = parse_only_jobs(args.only_jobs)
    runs_dir = Path(args.runs_dir)
    missing_rows = []
    job_dirs = iter_job_dirs(runs_dir, only_jobs, limit=args.limit)
    for job_dir in job_dirs:
        for stage in EXPECTED_STAGES:
            stage_dir = job_dir / stage
            if not stage_dir.exists():
                missing_rows.append({"job_id": job_dir.name, "missing_stage": stage})

    csv_write(output_path, missing_rows, fieldnames=["job_id", "missing_stage"])

    log_done(
        STEP_NAME,
        stats={"jobs": len(job_dirs), "missing": len(missing_rows)},
        elapsed=timer.elapsed(),
        log_path=log_path,
    )


if __name__ == "__main__":
    run_cli(main)
