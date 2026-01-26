"""Common helpers for the numbered pipeline scripts."""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results"
RUNS_DIR = ROOT / "runs"
TABLES_DIR = RESULTS_DIR / "tables"
LOGS_DIR = RESULTS_DIR / "logs"
CACHE_DIR = RESULTS_DIR / "cache"

STATUS_FIELDS = [
    "status_prepared",
    "status_submitted",
    "status_finished",
    "status_converged",
    "status_error_severe",
    "status_error_reason",
]

BASE_FIELDS = [
    "job_id",
    "run_id",
    "cif_name",
    "cif_path",
    "formula",
    "nsites",
    "density",
    "spg",
    "noncentrosymm",
    "has_mag_elem",
    *STATUS_FIELDS,
]


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def standard_parser(step: str, purpose: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=f"{step}",
        description=purpose,
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--verbose", action="store_true", help="enable verbose output")
    parser.add_argument("--dry-run", action="store_true", help="run without modifying runs/")
    parser.add_argument("--limit", type=int, default=0, help="limit items processed")
    parser.add_argument("--only-jobs", default="", help="comma-separated job_id list")
    parser.add_argument("--since", default="", help="only process files modified since epoch")
    return parser


def parse_only_jobs(value: str) -> set[str] | None:
    value = value.strip()
    if not value:
        return None
    return {item.strip() for item in value.split(",") if item.strip()}


def parse_since(value: str) -> float | None:
    value = value.strip()
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        raise ValueError("since must be a unix timestamp in seconds")


@dataclass
class StepTimer:
    start: float

    @classmethod
    def begin(cls) -> "StepTimer":
        return cls(start=time.time())

    def elapsed(self) -> float:
        return time.time() - self.start


def format_step(step: str, message: str) -> str:
    return f"[{step}] {message}"


def format_error(message: str, hint: str | None = None) -> str:
    line = f"[ERROR] {message}"
    if hint:
        line += f" | hint: {hint}"
    return line


def log_line(line: str, log_path: Path | None = None) -> None:
    print(line)
    if log_path:
        ensure_dir(log_path.parent)
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")


def log_step_start(step: str, inputs: list[Path], outputs: list[Path], log_path: Path) -> None:
    inputs_str = ", ".join(str(p) for p in inputs) if inputs else "none"
    outputs_str = ", ".join(str(p) for p in outputs) if outputs else "none"
    log_line(format_step("STEP", f"{step} | inputs: {inputs_str} | outputs: {outputs_str}"), log_path)


def log_done(step: str, stats: dict[str, str | int | float], elapsed: float, log_path: Path) -> None:
    stats_str = ", ".join(f"{k}={v}" for k, v in stats.items())
    log_line(format_step("DONE", f"{step} | {stats_str} | elapsed={elapsed:.2f}s"), log_path)


def log_error(message: str, hint: str | None, log_path: Path) -> None:
    log_line(format_error(message, hint), log_path)


def csv_read(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        return [dict(row) for row in reader]


def csv_write(path: Path, rows: Iterable[dict[str, str]], fieldnames: list[str]) -> None:
    ensure_dir(path.parent)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def master_path() -> Path:
    return TABLES_DIR / "master.csv"


def load_master() -> list[dict[str, str]]:
    return csv_read(master_path())


def save_master(rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    csv_write(master_path(), rows, fieldnames)


def merge_master(
    rows: list[dict[str, str]],
    updates: list[dict[str, str]],
    fieldnames: list[str],
) -> list[dict[str, str]]:
    index = {row["job_id"]: row for row in rows}
    for update in updates:
        job_id = update["job_id"]
        base = index.get(job_id, {name: "" for name in fieldnames})
        for key, value in update.items():
            if key not in fieldnames:
                fieldnames.append(key)
            base[key] = value
        index[job_id] = base
    return list(index.values())


def normalize_job_id(index: int, cif_path: Path) -> str:
    stem = re.sub(r"[^A-Za-z0-9]+", "-", cif_path.stem).strip("-").lower()
    return f"{index:06d}-{stem}" if stem else f"{index:06d}"


def filter_rows_by_jobs(rows: list[dict[str, str]], job_ids: set[str] | None) -> list[dict[str, str]]:
    if not job_ids:
        return rows
    return [row for row in rows if row.get("job_id") in job_ids]


class VaspCache:
    def __init__(self, path: Path):
        self.path = path
        self.data = self._load()

    def _load(self) -> dict[str, dict[str, object]]:
        if not self.path.exists():
            return {}
        try:
            return json.loads(self.path.read_text())
        except json.JSONDecodeError:
            return {}

    def save(self) -> None:
        ensure_dir(self.path.parent)
        self.path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")

    def get(self, path: Path) -> dict[str, object] | None:
        key = str(path)
        entry = self.data.get(key)
        if not entry:
            return None
        try:
            stat = path.stat()
        except FileNotFoundError:
            return None
        if entry.get("size") == stat.st_size and entry.get("mtime") == stat.st_mtime:
            return entry.get("payload")  # type: ignore[return-value]
        return None

    def set(self, path: Path, payload: dict[str, object]) -> None:
        try:
            stat = path.stat()
        except FileNotFoundError:
            return
        self.data[str(path)] = {"size": stat.st_size, "mtime": stat.st_mtime, "payload": payload}


def read_tail(path: Path, size: int = 8192) -> str:
    try:
        with path.open("rb") as handle:
            handle.seek(max(handle.seek(0, 2) - size, 0))
            return handle.read().decode("utf-8", errors="ignore")
    except FileNotFoundError:
        return ""


def parse_oszicar(path: Path, cache: VaspCache) -> dict[str, object]:
    cached = cache.get(path)
    if cached:
        return cached
    text = read_tail(path)
    energy = ""
    for line in reversed(text.splitlines()):
        if "E0=" in line:
            energy = line.split("E0=")[-1].split()[0]
            break
    payload = {"energy_e0": energy, "ok": bool(text)}
    cache.set(path, payload)
    return payload


def parse_outcar(path: Path, cache: VaspCache) -> dict[str, object]:
    cached = cache.get(path)
    if cached:
        return cached
    text = read_tail(path, size=16384)
    converged = "Voluntary context switches" in text or "General timing and accounting informations" in text
    payload = {"converged": converged, "ok": bool(text)}
    cache.set(path, payload)
    return payload


def parse_vasprun(path: Path, cache: VaspCache) -> dict[str, object]:
    cached = cache.get(path)
    if cached:
        return cached
    text = read_tail(path, size=8192)
    payload = {"ok": bool(text), "has_ionic_steps": "<calculation>" in text}
    cache.set(path, payload)
    return payload


def iter_job_dirs(runs_dir: Path, job_ids: set[str] | None, limit: int = 0) -> list[Path]:
    if not runs_dir.exists():
        return []
    all_dirs = sorted([p for p in runs_dir.iterdir() if p.is_dir()])
    if job_ids:
        all_dirs = [p for p in all_dirs if p.name in job_ids]
    if limit > 0:
        all_dirs = all_dirs[:limit]
    return all_dirs


def run_cli(main_fn) -> None:
    try:
        main_fn()
    except SystemExit:
        raise
    except Exception as exc:  # pragma: no cover - consistent error formatting
        log_error(str(exc), "use --help for usage details", LOGS_DIR / "pipeline.log")
        sys.exit(1)
