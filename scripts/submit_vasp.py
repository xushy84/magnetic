"""Step 03: generate VASP run directories (no submission).

Inputs:
  - results/tables/master.csv or --cif-dir
Outputs:
  - runs/{job_id}/{stage}/POSCAR/INCAR/KPOINTS/POTCAR
Key fields:
  - status_prepared, run_id
"""

from pathlib import Path

import yaml
from pymatgen.core import Structure

from scripts._common import (
    RESULTS_DIR,
    RUNS_DIR,
    StepTimer,
    csv_write,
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
from scripts.utils_vasp import encut_for_mode, kppra_for_mode, make_potcar, write_text
from tools.gen_kpoints import kpoints_by_kppra

STAGES_ALL = [
    "stage1_relax",
    "stage2_static",
    "stage3_dos",
    "stage4_band",
    "stage5_soc_001",
    "stage5_soc_010",
    "stage5_soc_100",
    "stage6_berry",
]
STAGE_TEMPLATE_MAP = {
    "stage1_relax": "templates/INCAR.stage1.screen",
    "stage2_static": "templates/INCAR.stage2.screen",
    "stage3_dos": "templates/INCAR.stage3.prod",
    "stage6_berry": "templates/INCAR.stage6.berry.prod",
}
SCREEN_STAGES = {"stage1_relax", "stage2_static"}
STEP_NAME = "03_generate_runs"


def load_cfg(path: str):
    return yaml.safe_load(Path(path).read_text())


def write_stage(root: Path, structure: Structure, stage: str, cfg, potcar_dir: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    structure.to(fmt="poscar", filename=str(root / "POSCAR"))
    cache_dir = RESULTS_DIR / "cache" / "potcar"
    make_potcar(structure, potcar_dir, root / "POTCAR", cache_dir=cache_dir)
    mode = "screen" if stage in SCREEN_STAGES else "prod"
    encut = encut_for_mode(cfg, root / "POTCAR", mode)
    ispin = 2
    template_path = Path(STAGE_TEMPLATE_MAP.get(stage, "templates/INCAR.stage2.screen"))
    incar_template = template_path.read_text()
    if "{ENCUT_HIGH}" in incar_template:
        encut_high = encut_for_mode(cfg, root / "POTCAR", "prod")
        incar_template = incar_template.replace("{ENCUT_HIGH}", f"{encut_high:.1f}")
    incar_template = incar_template.replace("{ENCUT}", f"{encut:.1f}").replace(
        "{ISPIN}", str(ispin)
    )
    write_text(root / "INCAR", incar_template)
    kppra = kppra_for_mode(cfg, mode)
    kpoints = kpoints_by_kppra(structure, kppra=kppra, gamma=True)
    write_text(root / "KPOINTS", str(kpoints))


def iter_inputs(cif_dir: Path | None, master_rows: list[dict[str, str]]):
    if cif_dir:
        files = sorted(cif_dir.glob("**/*.cif"))
        for path in files:
            yield path.stem, path
        return
    for row in master_rows:
        path = Path(row.get("cif_path", ""))
        if path.exists():
            yield row["job_id"], path


def main() -> None:
    parser = standard_parser(STEP_NAME, "Generate VASP run directories from CIFs.")
    parser.add_argument("--cif-dir", default="", help="optional CIF directory")
    parser.add_argument("--potcar-dir", required=True, help="POTCAR root directory")
    parser.add_argument("--config", required=True, help="config YAML file")
    parser.add_argument("--stages", default="all", help="comma list or 'all'")
    parser.add_argument(
        "--out",
        default=str(RESULTS_DIR / "step03_prepare.csv"),
        help="output CSV path",
    )
    args = parser.parse_args()

    timer = StepTimer.begin()
    log_path = RESULTS_DIR / "logs" / f"{STEP_NAME}.log"
    log_step_start(
        STEP_NAME,
        inputs=[master_path()],
        outputs=[RUNS_DIR, Path(args.out)],
        log_path=log_path,
    )

    cfg = load_cfg(args.config)
    potcar_dir = Path(args.potcar_dir)
    if not potcar_dir.exists():
        log_error("potcar-dir does not exist", "check --potcar-dir path", log_path)
        raise SystemExit(1)

    master_rows = load_master()
    if not master_rows and not args.cif_dir:
        log_error("master.csv is missing or empty", "run step 00 or pass --cif-dir", log_path)
        raise SystemExit(1)

    requested = STAGES_ALL if args.stages == "all" else [s.strip() for s in args.stages.split(",")]
    only_jobs = parse_only_jobs(args.only_jobs)

    inputs = iter_inputs(Path(args.cif_dir) if args.cif_dir else None, master_rows)
    updates = []
    summary_rows = []
    processed = 0
    for job_id, path in inputs:
        if only_jobs and job_id not in only_jobs:
            continue
        processed += 1
        try:
            structure = Structure.from_file(str(path))
            run_root = RUNS_DIR / job_id
            if not args.dry_run:
                for stage in requested:
                    write_stage(run_root / stage, structure, stage, cfg, potcar_dir)
            updates.append({"job_id": job_id, "status_prepared": "true", "run_id": job_id})
            summary_rows.append(
                {"job_id": job_id, "run_dir": str(run_root), "prepared": "true"}
            )
        except Exception as exc:
            updates.append(
                {
                    "job_id": job_id,
                    "status_error_severe": "true",
                    "status_error_reason": f"prepare_fail:{exc}",
                }
            )
            summary_rows.append(
                {"job_id": job_id, "run_dir": "", "prepared": "false", "error": str(exc)}
            )

    if updates:
        fieldnames = list(master_rows[0].keys()) if master_rows else []
        merged = merge_master(master_rows, updates, fieldnames)
        save_master(merged, fieldnames)
    if summary_rows:
        output_path = Path(args.out)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        header = ["job_id", "run_dir", "prepared", "error"]
        csv_write(output_path, summary_rows, fieldnames=header)

    log_done(
        STEP_NAME,
        stats={
            "jobs": processed,
            "stages": len(requested),
            "dry_run": str(args.dry_run).lower(),
            "written": len(summary_rows),
        },
        elapsed=timer.elapsed(),
        log_path=log_path,
    )


if __name__ == "__main__":
    run_cli(main)
