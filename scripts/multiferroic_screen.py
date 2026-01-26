"""Step 01: mark multiferroic candidates based on screening results.

Inputs:
  - results/tables/master.csv
Outputs:
  - results/step01_multiferroic.csv
  - results/tables/master.csv (updates mf_* fields)
Key fields:
  - mf_has_lonepair_elem, mf_has_heavy_elem, mf_candidate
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

LONE = {"Bi", "Pb", "Te", "Se", "Sb", "Sn", "I"}
HEAVY = {"Bi", "Pb", "I", "Hg", "Pt", "Au", "W", "Ta", "Re", "Tl", "Sb"} | LONE
STEP_NAME = "01_multiferroic_screen"


def formula_elements(formula: str) -> list[str]:
    return [token for token in str(formula).replace("(", " ").replace(")", " ").split()]


def has_any(formula: str, group: set[str]) -> bool:
    return any(element in group for element in formula_elements(formula))


def main() -> None:
    parser = standard_parser(STEP_NAME, "Mark multiferroic candidates in master table.")
    parser.add_argument(
        "--out",
        default=str(RESULTS_DIR / "step01_multiferroic.csv"),
        help="output CSV path",
    )
    args = parser.parse_args()

    timer = StepTimer.begin()
    log_path = RESULTS_DIR / "logs" / f"{STEP_NAME}.log"
    output_path = Path(args.out)
    log_step_start(
        STEP_NAME, inputs=[master_path()], outputs=[output_path, master_path()], log_path=log_path
    )

    master_rows = load_master()
    if not master_rows:
        log_error("master.csv is missing or empty", "run step 00 first", log_path)
        raise SystemExit(1)

    df = pd.DataFrame(master_rows)
    df["mf_has_lonepair_elem"] = df["formula"].apply(lambda x: str(has_any(x, LONE)).lower())
    df["mf_has_heavy_elem"] = df["formula"].apply(lambda x: str(has_any(x, HEAVY)).lower())
    df["mf_candidate"] = (
        (df["noncentrosymm"].astype(str).str.lower() == "true")
        | (df["mf_has_lonepair_elem"] == "true")
    ) & (df["has_mag_elem"].astype(str).str.lower() == "true")
    df["mf_candidate"] = df["mf_candidate"].apply(lambda x: str(bool(x)).lower())

    only_jobs = parse_only_jobs(args.only_jobs)
    if only_jobs:
        df = df[df["job_id"].isin(only_jobs)]

    out_df = df[
        [
            "job_id",
            "cif_name",
            "formula",
            "nsites",
            "density",
            "spg",
            "noncentrosymm",
            "has_mag_elem",
            "mf_has_lonepair_elem",
            "mf_has_heavy_elem",
            "mf_candidate",
        ]
    ]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    out_df.to_csv(output_path, index=False)

    updates = df[["job_id", "mf_has_lonepair_elem", "mf_has_heavy_elem", "mf_candidate"]].to_dict(
        "records"
    )
    fieldnames = list(df.columns)
    merged = merge_master(master_rows, updates, fieldnames)
    save_master(merged, fieldnames)

    log_done(
        STEP_NAME,
        stats={"rows": len(out_df), "written": 1},
        elapsed=timer.elapsed(),
        log_path=log_path,
    )


if __name__ == "__main__":
    run_cli(main)
