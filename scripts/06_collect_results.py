"""Step 06: collect results.

Purpose:
  - Scan runs and update master status fields.
Inputs:
  - runs/{job_id}/stage*
  - results/tables/master.csv
Outputs:
  - results/step06_collect.csv
  - results/tables/master.csv
Key fields:
  - status_finished, status_converged, status_error_reason
"""

from scripts.collect_results import main as step_main
from scripts._common import run_cli


def main() -> None:
    step_main()


if __name__ == "__main__":
    run_cli(main)
