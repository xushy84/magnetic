"""Step 06: collect VASP run status into master table.

Inputs:
  - runs/{job_id}/stage*/{OUTCAR,OSZICAR,vasprun.xml}
  - results/tables/master.csv
Outputs:
  - results/step06_collect.csv
  - results/tables/master.csv (updates status_* fields)
"""

from pathlib import Path

from scripts._common import (
    RESULTS_DIR,
    RUNS_DIR,
    StepTimer,
    VaspCache,
    csv_write,
    iter_job_dirs,
    load_master,
    log_done,
    log_error,
    log_step_start,
    master_path,
    merge_master,
    parse_outcar,
    parse_oszicar,
    parse_vasprun,
    parse_only_jobs,
    run_cli,
    save_master,
    standard_parser,
)

STEP_NAME = "06_collect_results"


def collect_job(job_dir: Path, cache: VaspCache) -> dict[str, str]:
    status = {
        "status_finished": "false",
        "status_converged": "false",
        "status_error_severe": "false",
        "status_error_reason": "",
        "oszicar_energy_e0": "",
        "vasprun_ok": "false",
    }
    stages = sorted([p for p in job_dir.iterdir() if p.is_dir()])
    if not stages:
        status["status_error_severe"] = "true"
        status["status_error_reason"] = "no_stage_dirs"
        return status
    missing = 0
    converged_any = False
    for stage in stages:
        outcar = stage / "OUTCAR"
        oszicar = stage / "OSZICAR"
        vasprun = stage / "vasprun.xml"
        if outcar.exists():
            parsed = parse_outcar(outcar, cache)
            if parsed.get("converged"):
                converged_any = True
        else:
            missing += 1
        if oszicar.exists():
            status["oszicar_energy_e0"] = str(parse_oszicar(oszicar, cache).get("energy_e0", ""))
        if vasprun.exists():
            status["vasprun_ok"] = str(parse_vasprun(vasprun, cache).get("ok", False)).lower()
    if missing:
        status["status_error_reason"] = f"missing_outcar:{missing}"
    if converged_any:
        status["status_finished"] = "true"
        status["status_converged"] = "true"
    return status


def main() -> None:
    parser = standard_parser(STEP_NAME, "Collect run status from runs/ into master.")
    parser.add_argument(
        "--out",
        default=str(RESULTS_DIR / "step06_collect.csv"),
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
    cache = VaspCache(RESULTS_DIR / "cache" / "vasp_outputs.json")
    updates = []
    collected_rows = []
    job_dirs = iter_job_dirs(runs_dir, only_jobs, limit=args.limit)
    for job_dir in job_dirs:
        result = collect_job(job_dir, cache)
        row = {"job_id": job_dir.name, **result}
        collected_rows.append(row)
        updates.append(row)

    cache.save()
    csv_write(output_path, collected_rows, fieldnames=list(collected_rows[0].keys()) if collected_rows else ["job_id"])

    fieldnames = list(master_rows[0].keys())
    merged = merge_master(master_rows, updates, fieldnames)
    save_master(merged, fieldnames)

    log_done(
        STEP_NAME,
        stats={"jobs": len(job_dirs), "written": len(collected_rows)},
        elapsed=timer.elapsed(),
        log_path=log_path,
    )


if __name__ == "__main__":
    run_cli(main)
