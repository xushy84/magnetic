"""Step 03: generate runs directory.

Purpose:
  - Prepare run folders and VASP input files.
Inputs:
  - results/tables/master.csv or --cif-dir
Outputs:
  - runs/{job_id}/stage*
  - results/step03_prepare.csv
Key fields:
  - status_prepared, run_id
"""

from scripts.submit_vasp import main as step_main
from scripts._common import run_cli


def main() -> None:
    step_main()


if __name__ == "__main__":
    run_cli(main)
