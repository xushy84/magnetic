"""Step 02: rank candidates.

Purpose:
  - Rank candidates based on master fields.
Inputs:
  - results/tables/master.csv
Outputs:
  - results/step02_rank.csv
  - results/tables/master.csv
Key fields:
  - rank_score, rank_order
"""

from scripts.rank_and_generate import main as step_main
from scripts._common import run_cli


def main() -> None:
    step_main()


if __name__ == "__main__":
    run_cli(main)
