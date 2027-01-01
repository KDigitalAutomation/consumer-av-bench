"""Portable, explicit, local audiovisual benchmark evidence collector."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import shutil
import statistics
import subprocess
import sys
import threading
import time
from fractions import Fraction
from pathlib import Path
from typing import Any

VERSION = "0.1.0"
REVIEW_FIELDS = ("speech_sync", "identity", "motion_naturalness", "visual_artifacts", "audio_quality")


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def finite_number(value: Any) -> float | None:
    try:
        n = float(value)
        return n if math.isfinite(n) and n >= 0 else None
    except (ValueError, TypeError, OverflowError):
        return None


def inspect_media(path: Path) -> dict[str, Any]:
    """Collect only allowlisted technical fields, never filename, tags or metadata."""
    exe = shutil.which("ffprobe")
    if not exe:
        return {"status": "ffprobe_unavailable"}
    try:
        result = subprocess.run(
            [exe, "-v", "error", "-show_entries",
             "format=duration:stream=codec_type,codec_name,width,height,avg_frame_rate,duration,sample_rate,channels",
             "-of", "json", str(path.resolve())],
            capture_output=True, timeout=30, check=True,
        )
        obj = json.loads(result.stdout)
        streams = []
        for s in obj.get("streams", []):
            kind = s.get("codec_type")
            if kind not in ("audio", "video"):
                continue
            row = {"type": kind, "codec": s.get("codec_name"),
                   "duration_seconds": finite_number(s.get("duration"))}
            if kind == "video":
                row.update(width=s.get("width"), height=s.get("height"))
                try:
                    row["fps"] = float(Fraction(s.get("avg_frame_rate", "0/0")))
                except (ValueError, ZeroDivisionError, TypeError):
                    row["fps"] = None
            else:
                row.update(sample_rate=s.get("sample_rate"), channels=s.get("channels"))
            streams.append(row)
        return {"status": "ok" if streams else "no_av_stream",
                "duration_seconds": finite_number(obj.get("format", {}).get("duration")),
                "streams": streams, "bytes": path.stat().st_size}
    except (OSError, ValueError, subprocess.SubprocessError):
        return {"status": "probe_failed"}


class NvidiaSampler:
    """Optional device-wide memory sampling. No GPU IDs or host information."""
    def __init__(self, enabled: bool, interval: float = 0.5):
        self.exe = shutil.which("nvidia-smi") if enabled else None
        self.requested = enabled
        self.interval = interval
        self.stop_event = threading.Event()
        self.thread = None
        self.devices: dict[int, dict[str, Any]] = {}

    def sample(self) -> None:
        if not self.exe:
            return
        try:
            p = subprocess.run(
                [self.exe, "--query-gpu=index,name,memory.total,memory.used",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=3, check=True,
            )
            for line in p.stdout.splitlines():
                index, model, total, used = [v.strip() for v in line.split(",", 3)]
                i, capacity, memory = int(index), int(total), int(used)
                if memory < 0 or capacity <= 0:
                    continue
                entry = self.devices.setdefault(i, {"gpu": model, "total_mib": capacity,
                                                     "first_mib": memory, "peak_mib": memory,
                                                     "samples": 0})
                entry["peak_mib"] = max(entry["peak_mib"], memory)
                entry["samples"] += 1
        except (OSError, ValueError, subprocess.SubprocessError):
            return

    def _loop(self) -> None:
        while not self.stop_event.wait(self.interval):
            self.sample()

    def start(self) -> None:
        if self.exe:
            self.sample()  # initial sample outside benchmark timer
            self.thread = threading.Thread(target=self._loop, daemon=True)
            self.thread.start()

    def finish(self) -> dict[str, Any]:
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=4)
        return {"status": "sampled" if self.devices else ("unavailable" if self.requested else "not_requested"),
                "scope": "device-wide; not process-specific; sampled peak is a lower bound",
                "interval_seconds": self.interval, "devices": list(self.devices.values())}


def write_new(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, allow_nan=False)
        f.write("\n")


def record(args: argparse.Namespace) -> int:
    report = Path(args.report)
    media = Path(args.media)
    assets = [Path(i) for i in args.input]
    paths = [report.resolve(), media.resolve()] + [p.resolve() for p in assets]
    if len(set(paths)) != len(paths):
        raise ValueError("Report, media and input files must be distinct.")
    if report.exists() or media.exists():
        raise ValueError("Report and output media must not already exist. Use fresh paths.")
    if not assets or not all(p.is_file() for p in assets):
        raise ValueError("At least one existing input file is required.")
    if not args.run:
        raise ValueError("Supply the explicit command after --run (no shell expansion).")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        raise ValueError("Timeout must be finite and positive.")
    fingerprints = [digest(p) for p in assets]
    sampler = NvidiaSampler(args.nvidia)
    sampler.start()
    start = time.perf_counter()
    status, code = "launch_failed", None
    try:
        # The operator selected this command. No untrusted manifests are ever executed.
        result = subprocess.run(args.run, shell=False, timeout=args.timeout, check=False)
        code = result.returncode
        status = "completed" if code == 0 else "command_failed"
    except subprocess.TimeoutExpired:
        status = "timed_out"
    except OSError:
        status = "launch_failed"
    finally:
        wall = round(time.perf_counter() - start, 6)
        gpu = sampler.finish()
    metadata = inspect_media(media) if media.is_file() else {"status": "missing"}
    if status == "completed" and metadata["status"] != "ok":
        status = "media_unverified"
    try:
        if [digest(p) for p in assets] != fingerprints:
            status = "input_changed"
    except OSError:
        status = "input_changed"
    duration = metadata.get("duration_seconds")
    report_obj = {
        "schema_version": 1, "collector_version": VERSION, "evidence": args.evidence,
        "case_id": args.case, "task": args.task, "model": args.model,
        "revision": args.revision, "backend": args.backend, "run_type": args.run_type,
        "input_sha256": fingerprints,
        "environment": {"os_family": platform.system(), "architecture": platform.machine(),
                        "python": platform.python_version(), "hardware_label": args.hardware},
        "status": status, "exit_code": code, "wall_seconds": wall,
        "wall_per_output_second": round(wall / duration, 6) if duration else None,
        "gpu_memory": gpu, "media": metadata,
        "quality_review": {field: None for field in REVIEW_FIELDS},
        "limitations": ["wall time is the external command duration, not model-only time",
                        "media probe is structural, not a decoded quality or lip-sync evaluation"],
    }
    write_new(report, report_obj)
    print(f"{status}: {wall:.3f}s; report written (private until reviewed)")
    return 0 if status == "completed" else 1


def load_report(path: str) -> dict:
    obj = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(obj, dict) or obj.get("schema_version") != 1:
        raise ValueError("Unsupported report schema.")
    required = ("case_id", "task", "input_sha256", "environment", "model", "revision",
                "backend", "run_type", "status", "wall_seconds", "media", "evidence")
    if any(key not in obj for key in required):
        raise ValueError("Incomplete report.")
    if not isinstance(obj["input_sha256"], list) or not obj["input_sha256"]:
        raise ValueError("Missing input fingerprints.")
    if not isinstance(obj["environment"], dict) or not isinstance(obj["media"], dict):
        raise ValueError("Invalid report metadata.")
    if finite_number(obj["wall_seconds"]) is None:
        raise ValueError("Invalid wall time.")
    return obj


def comparison_key(obj: dict) -> tuple:
    media = obj["media"]
    spec = tuple((s.get("type"), s.get("width"), s.get("height"), s.get("fps"),
                  s.get("sample_rate"), s.get("channels"))
                 for s in media.get("streams", []) if isinstance(s, dict))
    return (obj["case_id"], obj["task"], tuple(obj["input_sha256"]),
            json.dumps(obj["environment"], sort_keys=True), obj["run_type"],
            obj["evidence"], media.get("duration_seconds"), spec)


def compare(args: argparse.Namespace) -> int:
    reports = [load_report(p) for p in args.reports]
    if any(r["status"] != "completed" for r in reports):
        raise ValueError("A failed or unverified run cannot be ranked. Inspect its report separately.")
    if len({comparison_key(r) for r in reports}) != 1:
        raise ValueError("Not comparable: input/case/hardware/run type/evidence/output format or duration differs.")
    groups: dict[tuple, list[float]] = {}
    for r in reports:
        groups.setdefault((r["model"], r["revision"], r["backend"]), []).append(float(r["wall_seconds"]))
    print("Model | Revision | Backend | Runs | Median wall seconds")
    for (model, revision, backend), values in sorted(groups.items(), key=lambda p: statistics.median(p[1])):
        print(f"{model} | {revision} | {backend} | {len(values)} | {statistics.median(values):.3f}")
    print("Runtime only. No quality, commercial-use or model superiority claims.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    subs = parser.add_subparsers(dest="action", required=True)
    p = subs.add_parser("record", help="Run an explicit local command and record evidence")
    p.add_argument("--case", required=True, help="Non-sensitive case label")
    p.add_argument("--evidence", choices=("measured_local_run", "synthetic_smoke"), default="measured_local_run")
    p.add_argument("--task", choices=("tts", "lip-sync", "video", "other"), required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--revision", required=True, help="Version or immutable revision")
    p.add_argument("--backend", required=True)
    p.add_argument("--hardware", required=True, help="Non-sensitive label including GPU, RAM, driver/runtime")
    p.add_argument("--run-type", choices=("cold", "warm", "unknown"), default="unknown")
    p.add_argument("--input", action="append", required=True, help="Repeat in consistent order")
    p.add_argument("--media", required=True, help="Fresh generated media path")
    p.add_argument("--report", required=True, help="Fresh JSON report path")
    p.add_argument("--timeout", type=float, default=600)
    p.add_argument("--nvidia", action="store_true", help="Sample device-wide NVIDIA memory")
    p.add_argument("--run", nargs=argparse.REMAINDER, required=True, help="Explicit command; must be last")
    p = subs.add_parser("compare", help="Compare comparable completed runs; report median runtime")
    p.add_argument("reports", nargs="+")
    args = parser.parse_args(argv)
    try:
        return record(args) if args.action == "record" else compare(args)
    except (ValueError, OSError, TypeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
