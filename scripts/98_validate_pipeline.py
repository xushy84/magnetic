"""Step 98: pipeline doctor.

Purpose:
  - Validate environment, master schema, and runs integrity.
Inputs:
  - results/tables/master.csv
  - runs/ directory
Outputs:
  - results/logs/98_validate_pipeline.log
Key fields:
  - master schema (job_id, status fields)
"""

from pathlib import Path

from scripts._common import (
    BASE_FIELDS,
    RESULTS_DIR,
    RUNS_DIR,
    StepTimer,
    csv_read,
    iter_job_dirs,
    log_done,
    log_error,
    log_step_start,
    master_path,
    parse_only_jobs,
    run_cli,
    standard_parser,
)

STEP_NAME = "98_validate_pipeline"


def main() -> None:
    parser = standard_parser(STEP_NAME, "Validate pipeline prerequisites and outputs.")
    parser.add_argument("--potcar-dir", default="", help="POTCAR root directory")
    parser.add_argument("--runs-dir", default=str(RUNS_DIR), help="runs directory")
    args = parser.parse_args()

    timer = StepTimer.begin()
    log_path = RESULTS_DIR / "logs" / f"{STEP_NAME}.log"
    log_step_start(
        STEP_NAME,
        inputs=[Path(args.runs_dir), master_path()],
        outputs=[RESULTS_DIR],
        log_path=log_path,
    )

    issues = 0
    if args.potcar_dir:
        potcar_dir = Path(args.potcar_dir)
        if not potcar_dir.exists():
            log_error("potcar-dir does not exist", "set --potcar-dir or POTCAR_DIR", log_path)
            issues += 1

    master_rows = csv_read(master_path())
    if not master_rows:
        log_error("master.csv is missing or empty", "run step 00 first", log_path)
        issues += 1
        master_ids = set()
    else:
        master_ids = {row.get("job_id", "") for row in master_rows}
        missing_fields = [field for field in BASE_FIELDS if field not in master_rows[0]]
        if missing_fields:
            log_error(
                f"master.csv missing fields: {missing_fields}",
                "run migration or re-run step 00",
                log_path,
            )
            issues += 1

    only_jobs = parse_only_jobs(args.only_jobs)
    runs_dir = Path(args.runs_dir)
    orphan_jobs = []
    missing_jobs = []
    for job_dir in iter_job_dirs(runs_dir, only_jobs, limit=args.limit):
        if job_dir.name not in master_ids:
            orphan_jobs.append(job_dir.name)
    for job_id in master_ids:
        if only_jobs and job_id not in only_jobs:
            continue
        if not (runs_dir / job_id).exists():
            missing_jobs.append(job_id)

    if orphan_jobs:
        log_error(
            f"orphan run directories: {len(orphan_jobs)}",
            "remove or add to master.csv",
            log_path,
        )
        issues += 1
    if missing_jobs:
        log_error(
            f"jobs missing run directories: {len(missing_jobs)}",
            "run step 03 to prepare runs",
            log_path,
        )
        issues += 1

    log_done(
        STEP_NAME,
        stats={"issues": issues, "orphan_runs": len(orphan_jobs), "missing_runs": len(missing_jobs)},
        elapsed=timer.elapsed(),
        log_path=log_path,
    )

    if issues:
        raise SystemExit(1)


if __name__ == "__main__":
    run_cli(main)
