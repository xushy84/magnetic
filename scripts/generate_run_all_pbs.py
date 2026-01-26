import argparse
from pathlib import Path

import yaml

from scripts.utils_vasp import render_pbs


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--workdir", required=True)
    parser.add_argument("--out", default="run_all_progress.pbs")
    args = parser.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text())
    workdir = Path(args.workdir)
    out = workdir / args.out
    render_pbs(cfg, workdir, out)
    print("Wrote", out)


if __name__ == "__main__":
    main()
