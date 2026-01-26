import json
import re
import shutil
from pathlib import Path

ALT_SUFFIX = ["", "_pv", "_sv", "_h", "_d"]


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def write_text(path: Path, content: str) -> None:
    ensure_parent(path)
    path.write_text(content, encoding="utf-8")


def find_potcar_for_element(root: Path, symbol: str) -> Path:
    for suffix in ALT_SUFFIX:
        potcar_path = root / f"{symbol}{suffix}" / "POTCAR"
        if potcar_path.exists():
            return potcar_path
    raise FileNotFoundError(f"POTCAR for {symbol} not under {root}")


def _potcar_cache_key(symbols: list[str]) -> str:
    return "_".join(sorted(symbols))


def make_potcar(structure, root: Path, out: Path, cache_dir: Path | None = None):
    symbols = [sp.symbol for sp in structure.composition.elements]
    cache_key = _potcar_cache_key(symbols)
    if cache_dir:
        cached = cache_dir / cache_key / "POTCAR"
        if cached.exists():
            ensure_parent(out)
            shutil.copy(cached, out)
            return symbols
    parts = [find_potcar_for_element(root, sym) for sym in symbols]
    ensure_parent(out)
    with out.open("wb") as fo:
        for potcar_path in parts:
            fo.write(potcar_path.read_bytes())
    if cache_dir:
        cached = cache_dir / cache_key / "POTCAR"
        ensure_parent(cached)
        shutil.copy(out, cached)
    write_text(
        out.with_suffix(".used.json"),
        json.dumps(
            [{"element": sym, "path": str(potcar)} for sym, potcar in zip(symbols, parts)],
            indent=2,
        ),
    )
    return symbols


def get_max_enmax(potcar_path: Path) -> float:
    text = potcar_path.read_text(errors="ignore")
    values = [float(x) for x in re.findall(r"ENMAX\s*=\s*([0-9.]+)", text)]
    return max(values) if values else 520.0


def render_pbs(cfg, workdir: Path, out: Path) -> None:
    template = workdir.parent / "templates" / "PBS.run_all_progress.template.pbs"
    if not template.exists():
        template = Path("templates") / "PBS.run_all_progress.template.pbs"
    pbs_cfg = cfg.get("pbs", {})
    vasp_cfg = cfg.get("vasp", {})
    walltime = int(pbs_cfg.get("walltime_hours", 48))
    content = (
        template.read_text()
        .replace("{{ACCOUNT}}", str(pbs_cfg.get("account", "YOUR_ACCOUNT")))
        .replace("{{QUEUE}}", str(pbs_cfg.get("queue", "batch")))
        .replace("{{NODES}}", str(pbs_cfg.get("nodes_per_job", 1)))
        .replace("{{PPN}}", str(pbs_cfg.get("ppn", 16)))
        .replace("{{WALLTIME}}", f"{walltime:02d}:00:00")
        .replace("{{VASP_EXE}}", str(vasp_cfg.get("exe", "vasp_std")))
    )
    write_text(out, content)


def kppra_for_mode(cfg, mode: str) -> int:
    run_cfg = cfg.get("run", {})
    key = "kppra_screen" if mode == "screen" else "kppra_prod"
    return int(run_cfg.get(key, 2000))


def encut_for_mode(cfg, potcar_path: Path, mode: str) -> float:
    enmax = get_max_enmax(potcar_path)
    run_cfg = cfg.get("run", {})
    key = "encut_buffer_screen" if mode == "screen" else "encut_buffer_prod"
    buffer_factor = float(run_cfg.get(key, 1.0))
    return round(enmax * buffer_factor, 1)
