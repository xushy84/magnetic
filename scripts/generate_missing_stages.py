import argparse
import subprocess
from pathlib import Path
from typing import List

from scripts.submit_vasp import STAGES_ALL


def detect_indices(workdir: Path) -> List[int]:
    indices: List[int] = []
    for gen_dir in sorted(workdir.glob("gen_*")):
        try:
            indices.append(int(gen_dir.name.replace("gen_", "")))
        except ValueError:
            continue
    return indices


def missing_stages(workdir: Path, index: int, stages: List[str]) -> List[str]:
    gen_dir = workdir / f"gen_{index}"
    missing: List[str] = []
    for stage in stages:
        stage_dir = gen_dir / stage
        incar = stage_dir / "INCAR"
        if not stage_dir.exists() or not incar.exists():
            missing.append(stage)
    return missing


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workdir", required=True)
    parser.add_argument("--cif-dir", required=True)
    parser.add_argument("--potcar-dir", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--stages", default="all")
    args = parser.parse_args()

    workdir = Path(args.workdir)
    stages = STAGES_ALL if args.stages == "all" else [s.strip() for s in args.stages.split(",") if s.strip()]

    indices = detect_indices(workdir)
    for idx in indices:
        missing = missing_stages(workdir, idx, stages)
        if not missing:
            continue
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
            str(idx),
            "--stages",
            ",".join(missing),
        ]
        print("Calling:", " ".join(cmd))
        subprocess.check_call(cmd)


if __name__ == "__main__":
    main()
