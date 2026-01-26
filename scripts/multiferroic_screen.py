import argparse
from pathlib import Path

import pandas as pd

LONE = {"Bi", "Pb", "Te", "Se", "Sb", "Sn", "I"}
HEAVY = {"Bi", "Pb", "I", "Hg", "Pt", "Au", "W", "Ta", "Re", "Tl", "Sb"} | LONE


def _formula_elements(formula: str) -> list[str]:
    return [token for token in str(formula).replace("(", " ").replace(")", " ").split()]


def _has_any(formula: str, group: set[str]) -> bool:
    return any(element in group for element in _formula_elements(formula))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cif-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--merge-all-screen", action="store_true")
    parser.add_argument("--all-screen", default="results/all_screen.csv")
    args = parser.parse_args()

    df = pd.read_csv(args.all_screen)
    df["has_lonepair_elem"] = df["formula"].apply(lambda x: _has_any(x, LONE))
    df["has_heavy_elem"] = df["formula"].apply(lambda x: _has_any(x, HEAVY))
    df["multiferroic_candidate"] = (
        (df["noncentrosymm"] | df["has_lonepair_elem"]) & df["has_mag_elem"]
    )
    out = df[
        [
            "index",
            "cif_name",
            "formula",
            "nsites",
            "density",
            "spg",
            "noncentrosymm",
            "has_mag_elem",
            "has_lonepair_elem",
            "has_heavy_elem",
            "multiferroic_candidate",
        ]
    ]
    Path("results").mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out, index=False)
    if args.merge_all_screen:
        out.to_csv("results/all_screen_with_multiferroic.csv", index=False)
    print("Wrote", args.out)


if __name__ == "__main__":
    main()
