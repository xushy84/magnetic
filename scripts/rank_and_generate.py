import argparse
import subprocess
from pathlib import Path

import pandas as pd


def score_row(row) -> float:
    score = 0.0
    if bool(row.get("multiferroic_candidate", False)):
        score += 2.0
    if bool(row.get("has_heavy_elem", False)):
        score += 0.5
    if bool(row.get("noncentrosymm", False)):
        score += 0.5
    nsites = max(1, int(row.get("nsites", 1)))
    score += 1.0 / (1 + 0.02 * nsites)
    return score


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True)
    parser.add_argument("--top", type=int, default=30)
    parser.add_argument("--out-csv", default="results/ranked_candidates.csv")
    parser.add_argument("--cif-dir")
    parser.add_argument("--workdir")
    parser.add_argument("--potcar-dir", required=True)
    parser.add_argument("--config", required=True)
    args = parser.parse_args()

    df = pd.read_csv(args.csv)
    if "score" not in df.columns:
        df["score"] = df.apply(score_row, axis=1)
    df = df.sort_values("score", ascending=False).reset_index(drop=True)
    top = df.head(args.top).copy()
    Path(args.out_csv).parent.mkdir(parents=True, exist_ok=True)
    top.to_csv(args.out_csv, index=False)
    print("Wrote", args.out_csv)
    if args.workdir and args.cif_dir:
        idxs = ",".join(str(int(i)) for i in top["index"].tolist())
        cmd = [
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
            idxs,
            "--stages",
            "stage1_relax,stage2_static",
        ]
        print("Calling:", " ".join(cmd))
        subprocess.check_call(cmd)


if __name__ == "__main__":
    main()
