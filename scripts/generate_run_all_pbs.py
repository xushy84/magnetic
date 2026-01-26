"""Generate PBS script for running all prepared jobs (no submission)."""

from pathlib import Path

import yaml

from scripts._common import RESULTS_DIR, StepTimer, log_done, log_step_start, run_cli, standard_parser
from scripts.utils_vasp import render_pbs

STEP_NAME = "04_generate_pbs"


def main() -> None:
    parser = standard_parser(STEP_NAME, "Generate PBS scripts for prepared runs.")
    parser.add_argument("--config", required=True, help="config YAML file")
    parser.add_argument("--runs-dir", default="runs", help="runs directory")
    parser.add_argument(
        "--out",
        default=str(RESULTS_DIR / "pbs" / "run_all_progress.pbs"),
        help="output PBS script",
    )
    args = parser.parse_args()

    timer = StepTimer.begin()
    log_path = RESULTS_DIR / "logs" / f"{STEP_NAME}.log"
    log_step_start(STEP_NAME, inputs=[Path(args.runs_dir)], outputs=[Path(args.out)], log_path=log_path)

    cfg = yaml.safe_load(Path(args.config).read_text())
    out = Path(args.out)
    render_pbs(cfg, Path(args.runs_dir), out)

    log_done(
        STEP_NAME,
        stats={"written": 1},
        elapsed=timer.elapsed(),
        log_path=log_path,
    )


if __name__ == "__main__":
    run_cli(main)
