"""Synthetic fixture only: does not run or compare AI models."""
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"
if RUNS.exists():
    raise SystemExit("runs/ already exists; choose a fresh checkout or move old local results.")
RUNS.mkdir()
seed = RUNS / "synthetic-input.txt"
seed.write_text("Synthetic FFmpeg test pattern, 1 second, 160x90, 10 fps.\n", encoding="utf-8")
for label in ("a", "b"):
    media = RUNS / f"demo-{label}.mp4"
    report = RUNS / f"demo-{label}.json"
    subprocess.run([
        sys.executable, str(ROOT / "avbench.py"), "record",
        "--case", "synthetic-technical-smoke-v1", "--task", "other", "--evidence", "synthetic_smoke",
        "--model", "ffmpeg-test-pattern", "--revision", "fixture-v1",
        "--backend", "cpu", "--hardware", "local CPU smoke test (not AI)",
        "--run-type", "unknown", "--input", str(seed),
        "--media", str(media), "--report", str(report), "--run",
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=160x90:rate=10",
        "-t", "1", "-pix_fmt", "yuv420p", "-c:v", "libx264", str(media),
    ], check=True)
