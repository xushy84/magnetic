import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from pymatgen.io.vasp.outputs import Outcar, Vasprun


@dataclass
class VaspResult:
    index: int
    stage: str
    path: str
    status: str
    formula: Optional[str] = None
    nsites: Optional[int] = None
    energy: Optional[float] = None
    energy_per_atom: Optional[float] = None
    bandgap: Optional[float] = None
    cbm: Optional[float] = None
    vbm: Optional[float] = None
    direct_gap: Optional[bool] = None
    total_magnetization: Optional[float] = None
    magmom: Optional[float] = None
    error: Optional[str] = None


def iter_stage_dirs(workdir: Path, stages: Optional[List[str]]) -> Iterable[Tuple[int, Path]]:
    for gen_dir in sorted(workdir.glob("gen_*")):
        try:
            idx = int(gen_dir.name.replace("gen_", ""))
        except ValueError:
            continue
        for stage_dir in sorted(gen_dir.iterdir()):
            if not stage_dir.is_dir():
                continue
            if stages and stage_dir.name not in stages:
                continue
            yield idx, stage_dir


def parse_vasprun(vasprun_path: Path) -> Tuple[Dict[str, Optional[float]], str]:
    try:
        vr = Vasprun(
            str(vasprun_path),
            parse_dos=False,
            parse_eigen=False,
            exception_on_bad_xml=False,
        )
    except Exception as exc:  # pragma: no cover - defensive
        return {}, f"vasprun_error:{exc}"
    data: Dict[str, Optional[float]] = {}
    data["status"] = "ok" if vr.converged else "not_converged"
    data["energy"] = vr.final_energy
    if vr.final_structure:
        data["formula"] = vr.final_structure.composition.reduced_formula
        data["nsites"] = len(vr.final_structure)
        if data["energy"] is not None and data["nsites"]:
            data["energy_per_atom"] = data["energy"] / data["nsites"]
    try:
        bandgap, cbm, vbm, is_direct = vr.eigenvalue_band_properties
        data["bandgap"] = bandgap
        data["cbm"] = cbm
        data["vbm"] = vbm
        data["direct_gap"] = is_direct
    except Exception:
        pass
    try:
        data["total_magnetization"] = float(vr.total_magnetization)
    except Exception:
        pass
    return data, data.get("status", "ok")


def parse_outcar(outcar_path: Path) -> Dict[str, Optional[float]]:
    data: Dict[str, Optional[float]] = {}
    try:
        outcar = Outcar(str(outcar_path))
        mag = outcar.total_mag
        if mag is not None:
            data["magmom"] = float(mag)
    except Exception:
        pass
    return data


def collect_results(workdir: Path, stages: Optional[List[str]]) -> List[VaspResult]:
    results: List[VaspResult] = []
    for idx, stage_dir in iter_stage_dirs(workdir, stages):
        vasprun_path = stage_dir / "vasprun.xml"
        outcar_path = stage_dir / "OUTCAR"
        data: Dict[str, Optional[float]] = {}
        status = "missing_vasprun"
        error: Optional[str] = None
        if vasprun_path.exists():
            data, status = parse_vasprun(vasprun_path)
            if status.startswith("vasprun_error"):
                error = status
                status = "vasprun_error"
        else:
            error = "vasprun.xml not found"
        if outcar_path.exists():
            data.update(parse_outcar(outcar_path))
        results.append(
            VaspResult(
                index=idx,
                stage=stage_dir.name,
                path=str(stage_dir),
                status=status,
                formula=data.get("formula"),
                nsites=data.get("nsites"),
                energy=data.get("energy"),
                energy_per_atom=data.get("energy_per_atom"),
                bandgap=data.get("bandgap"),
                cbm=data.get("cbm"),
                vbm=data.get("vbm"),
                direct_gap=data.get("direct_gap"),
                total_magnetization=data.get("total_magnetization"),
                magmom=data.get("magmom"),
                error=error,
            )
        )
    return results


def write_csv(out_path: Path, results: List[VaspResult]) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "index",
        "stage",
        "path",
        "status",
        "formula",
        "nsites",
        "energy",
        "energy_per_atom",
        "bandgap",
        "cbm",
        "vbm",
        "direct_gap",
        "total_magnetization",
        "magmom",
        "error",
    ]
    with out_path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for item in results:
            writer.writerow(item.__dict__)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workdir", required=True)
    parser.add_argument("--out", default="results/vasp_results.csv")
    parser.add_argument("--stages", default=None)
    args = parser.parse_args()

    stages = [s.strip() for s in args.stages.split(",")] if args.stages else None
    results = collect_results(Path(args.workdir), stages)
    write_csv(Path(args.out), results)
    print(f"Wrote {args.out} ({len(results)} rows)")


if __name__ == "__main__":
    main()
