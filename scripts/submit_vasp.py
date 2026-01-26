import argparse
from pathlib import Path

import yaml
from pymatgen.core import Structure
from tools.gen_kpoints import kpoints_by_kppra
from scripts.utils_vasp import make_potcar, encut_for_mode, kppra_for_mode, write_text
STAGES_ALL = [
    "stage1_relax",
    "stage2_static",
    "stage3_dos",
    "stage4_band",
    "stage5_soc_001",
    "stage5_soc_010",
    "stage5_soc_100",
    "stage6_berry",
]
STAGE_TEMPLATE_MAP = {
    "stage1_relax": "templates/INCAR.stage1.screen",
    "stage2_static": "templates/INCAR.stage2.screen",
    "stage3_dos": "templates/INCAR.stage3.prod",
    "stage6_berry": "templates/INCAR.stage6.berry.prod",
}
SCREEN_STAGES = {"stage1_relax", "stage2_static"}


def load_cfg(path: str):
    return yaml.safe_load(Path(path).read_text())


def write_stage(root: Path, structure: Structure, stage: str, cfg, potcar_dir: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    structure.to(fmt="poscar", filename=str(root / "POSCAR"))
    cache_dir = Path("work/potcar_cache")
    make_potcar(structure, potcar_dir, root / "POTCAR", cache_dir=cache_dir)
    mode = "screen" if stage in SCREEN_STAGES else "prod"
    encut = encut_for_mode(cfg, root / "POTCAR", mode)
    ispin = 2
    template_path = Path(STAGE_TEMPLATE_MAP.get(stage, "templates/INCAR.stage2.screen"))
    incar_template = template_path.read_text()
    if "{ENCUT_HIGH}" in incar_template:
        encut_high = encut_for_mode(cfg, root / "POTCAR", "prod")
        incar_template = incar_template.replace("{ENCUT_HIGH}", f"{encut_high:.1f}")
    incar_template = (
        incar_template.replace("{ENCUT}", f"{encut:.1f}").replace("{ISPIN}", str(ispin))
    )
    write_text(root / "INCAR", incar_template)
    kppra = kppra_for_mode(cfg, mode)
    kpoints = kpoints_by_kppra(structure, kppra=kppra, gamma=True)
    write_text(root / "KPOINTS", str(kpoints))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cif-dir", required=True)
    parser.add_argument("--potcar-dir", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--workdir", default="work/vasp_runs")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--stages", default="all")
    parser.add_argument("--indices", default=None)
    args = parser.parse_args()

    cfg = load_cfg(args.config)
    cif_root = Path(args.cif_dir)
    work = Path(args.workdir)
    work.mkdir(parents=True, exist_ok=True)
    potcar_dir = Path(args.potcar_dir)
    files = sorted(cif_root.glob("**/*.cif"))
    if args.limit > 0:
        files = files[: args.limit]
    requested = (
        STAGES_ALL if args.stages == "all" else [s.strip() for s in args.stages.split(",")]
    )
    idx_set = {x.strip() for x in args.indices.split(",")} if args.indices else None
    for idx, path in enumerate(files):
        if idx_set and (str(idx) not in idx_set and path.name not in idx_set):
            continue
        structure = Structure.from_file(str(path))
        gen = work / f"gen_{idx}"
        for stage in requested:
            write_stage(gen / stage, structure, stage, cfg, potcar_dir)
    print("Done.")


if __name__ == "__main__":
    main()
