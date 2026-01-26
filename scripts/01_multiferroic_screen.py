"""Step 01: mark multiferroic candidates.

Purpose:
  - Add multiferroic flags to master table.
Inputs:
  - results/tables/master.csv
Outputs:
  - results/step01_multiferroic.csv
  - results/tables/master.csv
Key fields:
  - mf_has_lonepair_elem, mf_has_heavy_elem, mf_candidate
"""

from scripts.multiferroic_screen import main as step_main
from scripts._common import run_cli


def main() -> None:
    step_main()


if __name__ == "__main__":
    run_cli(main)
