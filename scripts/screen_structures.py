import argparse
import csv
from pathlib import Path

from tqdm import tqdm
from pymatgen.core import Structure
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer
MAG_ELEMS = set("V Cr Mn Fe Co Ni Gd Tb Dy Ho Er Tm Yb Ce Pr Nd Eu".split())
FIELDNAMES = [
    "index",
    "cif_name",
    "cif_path",
    "formula",
    "nsites",
    "density",
    "spg",
    "noncentrosymm",
    "has_mag_elem",
]


def _formula_row(index: int, path: Path) -> dict:
    structure = Structure.from_file(str(path))
    analyzer = SpacegroupAnalyzer(structure, symprec=1e-3)
    dataset = analyzer.get_symmetry_dataset()
    noncent = not dataset.get("has_inversion", False)
    elements = [el.symbol for el in structure.composition.elements]
    return dict(
        index=index,
        cif_name=path.name,
        cif_path=str(path),
        formula=str(structure.composition.reduced_formula),
        nsites=len(structure),
        density=round(structure.density, 3),
        spg=dataset.get("international", "?"),
        noncentrosymm=noncent,
        has_mag_elem=any(el in MAG_ELEMS for el in elements),
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cif-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    root = Path(args.cif_dir)
    files = sorted(root.glob("**/*.cif"))
    if args.limit > 0:
        files = files[: args.limit]
    rows = []
    for i, path in enumerate(tqdm(files, desc="scan CIF")):
        try:
            rows.append(_formula_row(i, path))
        except Exception:
            rows.append(
                dict(
                    index=i,
                    cif_name=path.name,
                    cif_path=str(path),
                    formula="PARSE_FAIL",
                    nsites=0,
                    density=0,
                    spg="?",
                    noncentrosymm=False,
                    has_mag_elem=False,
                )
            )
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="") as fo:
        writer = csv.DictWriter(fo, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {args.out} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
