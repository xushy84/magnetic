import argparse
import subprocess
from pathlib import Path
from typing import List, Optional

import pandas as pd
import yaml


def load_cfg(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def filter_candidates(df: pd.DataFrame, cfg: dict, stage: str) -> pd.DataFrame:
    run_cfg = cfg.get("run", {})
    gap_threshold = float(run_cfg.get("gap_threshold", 0.1))
    mag_threshold = float(run_cfg.get("mag_threshold", 0.5))
    stage_df = df[df["stage"] == stage].copy()
    stage_df = stage_df[
        (stage_df["bandgap"].fillna(0) >= gap_threshold)
        & (stage_df["total_magnetization"].fillna(0) >= mag_threshold)
    ]
    return stage_df


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--vasp-results", default="results/vasp_results.csv")
    parser.add_argument("--screen", default=None)
    parser.add_argument("--config", required=True)
    parser.add_argument("--stage", default="stage2_static")
    parser.add_argument("--out", default="results/decision.csv")
    parser.add_argument("--cif-dir")
    parser.add_argument("--potcar-dir")
    parser.add_argument("--workdir")
    parser.add_argument("--next-stages", default="stage3_dos,stage4_band,stage5_soc_001,stage5_soc_010,stage5_soc_100,stage6_berry")
    args = parser.parse_args()

    cfg = load_cfg(args.config)
    vasp_df = pd.read_csv(args.vasp_results)
    selected = filter_candidates(vasp_df, cfg, args.stage)

    if args.screen:
        screen_df = pd.read_csv(args.screen)
        if "multiferroic_candidate" in screen_df.columns:
            selected = selected.merge(screen_df[["index", "multiferroic_candidate"]], on="index", how="left")
            selected = selected[selected["multiferroic_candidate"] == True]  # noqa: E712

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    selected.to_csv(args.out, index=False)
    print(f"Wrote {args.out} ({len(selected)} rows)")

    if args.cif_dir and args.potcar_dir and args.workdir and len(selected) > 0:
        idxs = ",".join(str(int(i)) for i in selected["index"].tolist())
        stages = [s.strip() for s in args.next_stages.split(",") if s.strip()]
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
            idxs,
            "--stages",
            ",".join(stages),
        ]
        print("Calling:", " ".join(cmd))
        subprocess.check_call(cmd)


if __name__ == "__main__":
    main()
