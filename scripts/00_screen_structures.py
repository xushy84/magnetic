"""Step 00: screen CIF structures.

Purpose:
  - Screen CIF files for symmetry + magnetic element flags.
Inputs:
  - --cif-dir (CIF directory)
Outputs:
  - results/step00_screen.csv
  - results/tables/master.csv
Key fields:
  - job_id, formula, spg, noncentrosymm, has_mag_elem
"""

from scripts.screen_structures import main as step_main
from scripts._common import run_cli


def main() -> None:
    step_main()


if __name__ == "__main__":
    run_cli(main)
