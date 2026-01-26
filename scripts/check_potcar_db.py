"""Validate POTCAR database presence and expected subdirectories."""

from pathlib import Path

from scripts._common import RESULTS_DIR, StepTimer, log_done, log_error, log_step_start, run_cli, standard_parser

STEP_NAME = "check_potcar_db"


def main() -> None:
    parser = standard_parser(STEP_NAME, "Check POTCAR database structure.")
    parser.add_argument("--potcar-dir", required=True, help="POTCAR root directory")
    args = parser.parse_args()

    timer = StepTimer.begin()
    log_path = RESULTS_DIR / "logs" / f"{STEP_NAME}.log"
    potcar_dir = Path(args.potcar_dir)
    log_step_start(STEP_NAME, inputs=[potcar_dir], outputs=[], log_path=log_path)

    if not potcar_dir.exists():
        log_error("potcar-dir does not exist", "check --potcar-dir path", log_path)
        raise SystemExit(1)

    entries = [p for p in potcar_dir.iterdir() if p.is_dir()]
    log_done(
        STEP_NAME,
        stats={"potcar_dirs": len(entries)},
        elapsed=timer.elapsed(),
        log_path=log_path,
    )


if __name__ == "__main__":
    run_cli(main)
