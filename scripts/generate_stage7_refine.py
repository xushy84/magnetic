import argparse
import subprocess
from pathlib import Path
from typing import List, Optional

import pandas as pd


def load_indices(vasp_results: Path, stage: Optional[str]) -> List[int]:
    df = pd.read_csv(vasp_results)
    if stage:
        df = df[df["stage"] == stage]
    return sorted({int(i) for i in df["index"].tolist()})


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cif-dir", required=True)
    parser.add_argument("--potcar-dir", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--workdir", required=True)
    parser.add_argument("--indices", default=None)
    parser.add_argument("--vasp-results", default="results/vasp_results.csv")
    parser.add_argument("--from-stage", default="stage6_berry")
    args = parser.parse_args()

    if args.indices:
        indices = [int(x.strip()) for x in args.indices.split(",") if x.strip()]
    else:
        indices = load_indices(Path(args.vasp_results), args.from_stage)

    if not indices:
        print("No indices found for stage7 refinement.")
        return

    cmd: List[str] = [
        "python",
        "-m",
        "scripts.submit_vasp",
        "--cif-dir",
        args.cif_dir,
        "--potcar-dir",
        args.potcar_dir,
        "--config",
        args.config,
        "--workdir",
        args.workdir,
        "--indices",
        ",".join(str(i) for i in indices),
        "--stages",
        "stage7_refine",
    ]
    print("Calling:", " ".join(cmd))
    subprocess.check_call(cmd)


if __name__ == "__main__":
    main()
