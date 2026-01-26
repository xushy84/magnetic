"""Step 04: generate PBS script.

Purpose:
  - Create scheduler script for prepared runs.
Inputs:
  - runs/ directory
Outputs:
  - results/pbs/run_all_progress.pbs
Key fields:
  - PBS config placeholders
"""

from scripts.generate_run_all_pbs import main as step_main
from scripts._common import run_cli


def main() -> None:
    step_main()


if __name__ == "__main__":
    run_cli(main)
