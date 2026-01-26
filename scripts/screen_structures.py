"""Step 00: screen CIF structures for symmetry and magnetic elements.

Inputs:
  - CIF files under --cif-dir
Outputs:
  - results/step00_screen.csv
  - results/tables/master.csv (appends/updates base fields)
Key fields:
  - job_id, cif_path, formula, spg, noncentrosymm, has_mag_elem
"""

from pathlib import Path

from pymatgen.core import Structure
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer
from tqdm import tqdm

from scripts._common import (
    BASE_FIELDS,
    RESULTS_DIR,
    StepTimer,
    csv_write,
    load_master,
    log_done,
    log_error,
    log_step_start,
    master_path,
    merge_master,
    normalize_job_id,
    parse_only_jobs,
    parse_since,
    run_cli,
    save_master,
    standard_parser,
)

MAG_ELEMS = set("V Cr Mn Fe Co Ni Gd Tb Dy Ho Er Tm Yb Ce Pr Nd Eu".split())
STEP_NAME = "00_screen_structures"


def build_row(index: int, path: Path) -> dict[str, str]:
    structure = Structure.from_file(str(path))
    analyzer = SpacegroupAnalyzer(structure, symprec=1e-3)
    dataset = analyzer.get_symmetry_dataset()
    noncent = not dataset.get("has_inversion", False)
    elements = [el.symbol for el in structure.composition.elements]
    return dict(
        job_id=normalize_job_id(index, path),
        run_id="",
        cif_name=path.name,
        cif_path=str(path),
        formula=str(structure.composition.reduced_formula),
        nsites=str(len(structure)),
        density=str(round(structure.density, 3)),
        spg=dataset.get("international", "?"),
        noncentrosymm=str(noncent),
        has_mag_elem=str(any(el in MAG_ELEMS for el in elements)),
        status_prepared="true",
        status_submitted="false",
        status_finished="false",
        status_converged="false",
        status_error_severe="false",
        status_error_reason="",
    )


def main() -> None:
    parser = standard_parser(STEP_NAME, "Screen CIFs for symmetry and magnetic elements.")
    parser.add_argument("--cif-dir", required=True, help="directory containing CIF files")
    parser.add_argument(
        "--out",
        default=str(RESULTS_DIR / "step00_screen.csv"),
        help="output CSV path",
    )
    args = parser.parse_args()

    timer = StepTimer.begin()
    log_path = RESULTS_DIR / "logs" / f"{STEP_NAME}.log"
    output_path = Path(args.out)
    log_step_start(
        STEP_NAME,
        inputs=[Path(args.cif_dir)],
        outputs=[output_path, master_path()],
        log_path=log_path,
    )

    cif_root = Path(args.cif_dir)
    if not cif_root.exists():
        log_error("cif-dir does not exist", "check --cif-dir path", log_path)
        raise SystemExit(1)

    since = parse_since(args.since) if args.since else None
    only_jobs = parse_only_jobs(args.only_jobs)

    files = sorted(cif_root.glob("**/*.cif"))
    if since:
        files = [f for f in files if f.stat().st_mtime >= since]
    if args.limit > 0:
        files = files[: args.limit]

    rows: list[dict[str, str]] = []
    skipped = 0
    for i, path in enumerate(tqdm(files, desc="scan CIF", disable=not args.verbose)):
        job_id = normalize_job_id(i, path)
        if only_jobs and job_id not in only_jobs:
            skipped += 1
            continue
        try:
            rows.append(build_row(i, path))
        except Exception as exc:  # keep processing
            rows.append(
                dict(
                    job_id=job_id,
                    run_id="",
                    cif_name=path.name,
                    cif_path=str(path),
                    formula="PARSE_FAIL",
                    nsites="0",
                    density="0",
                    spg="?",
                    noncentrosymm="false",
                    has_mag_elem="false",
                    status_prepared="false",
                    status_submitted="false",
                    status_finished="false",
                    status_converged="false",
                    status_error_severe="true",
                    status_error_reason=f"parse_fail:{exc}",
                )
            )

    csv_write(output_path, rows, fieldnames=BASE_FIELDS)
    master_rows = load_master()
    fieldnames = list(master_rows[0].keys()) if master_rows else []
    for field in BASE_FIELDS:
        if field not in fieldnames:
            fieldnames.append(field)
    merged = merge_master(master_rows, rows, fieldnames)
    save_master(merged, fieldnames)

    log_done(
        STEP_NAME,
        stats={"scanned": len(files), "written": len(rows), "skipped": skipped},
        elapsed=timer.elapsed(),
        log_path=log_path,
    )


if __name__ == "__main__":
    run_cli(main)
