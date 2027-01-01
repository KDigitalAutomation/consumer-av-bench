import copy
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

import avbench


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name)
        self.input = self.root / "private-example.txt"
        self.input.write_text("synthetic input", encoding="utf-8")
        self.base = dict(schema_version=1, case_id="synthetic", task="video",
                         input_sha256=["abc"], environment={"hardware_label":"test"},
                         model="test", revision="v1", backend="cpu", run_type="cold",
                         status="completed", wall_seconds=2.0, evidence="synthetic",
                         media={"duration_seconds":1.0, "streams":[{"type":"video", "width":16, "height":16, "fps":1}]})

    def tearDown(self):
        self.temp.cleanup()

    def write(self, name, obj):
        p = self.root / name
        avbench.write_new(p, obj)
        return str(p)

    def cli(self, *args):
        return subprocess.run([sys.executable, str(pathlib.Path(avbench.__file__)), *args],
                              capture_output=True, text=True, timeout=25)

    def test_digest(self):
        self.assertEqual(len(avbench.digest(self.input)), 64)

    def test_nonfinite(self):
        for v in ("NaN", "inf", -1, None):
            self.assertIsNone(avbench.finite_number(v))

    def test_no_overwrite(self):
        p = pathlib.Path(self.write("test.json", self.base))
        with self.assertRaises(FileExistsError):
            avbench.write_new(p, {"different": 1})
        self.assertEqual(json.loads(p.read_text()), self.base)

    def test_comparable_median(self):
        a = self.write("a.json", self.base)
        b = self.write("b.json", dict(self.base, wall_seconds=4.0))
        out = self.cli("compare", a, b)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("2 | 3.000", out.stdout)

    def test_reject_different_input(self):
        a = self.write("a.json", self.base)
        b = self.write("b.json", dict(self.base, input_sha256=["different"]))
        self.assertEqual(self.cli("compare", a, b).returncode, 2)

    def test_reject_different_hardware(self):
        a = self.write("a.json", self.base)
        b = self.write("b.json", dict(self.base, environment={"hardware_label":"other"}))
        self.assertEqual(self.cli("compare", a, b).returncode, 2)

    def test_reject_different_run_type(self):
        a = self.write("a.json", self.base)
        b = self.write("b.json", dict(self.base, run_type="warm"))
        self.assertEqual(self.cli("compare", a, b).returncode, 2)

    def test_reject_failed(self):
        a = self.write("a.json", self.base)
        b = self.write("b.json", dict(self.base, status="command_failed"))
        self.assertEqual(self.cli("compare", a, b).returncode, 2)

    def test_reject_different_output_spec(self):
        a = self.write("a.json", self.base)
        b_obj = copy.deepcopy(self.base)
        b_obj["media"]["streams"][0]["width"] = 32
        b = self.write("b.json", b_obj)
        self.assertEqual(self.cli("compare", a, b).returncode, 2)

    def record_args(self, command):
        return ["record","--case","synthetic","--task","other","--model","fixture",
                "--revision","v1","--backend","cpu","--hardware","test",
                "--input",str(self.input),"--media",str(self.root/"out.mp4"),
                "--report",str(self.root/"run.json"),"--run",*command]

    def test_command_failed_and_private_path_not_recorded(self):
        result = self.cli(*self.record_args([sys.executable, "-c", "raise SystemExit(7)"]))
        self.assertEqual(result.returncode, 1)
        contents = (self.root/"run.json").read_text()
        self.assertEqual(json.loads(contents)["exit_code"], 7)
        self.assertNotIn(str(self.root), contents)
        self.assertNotIn("private-example.txt", contents)
        self.assertNotIn("raise SystemExit", contents)

    def test_input_changed_detected(self):
        result = self.cli(*self.record_args([sys.executable, "-c", f"open({str(self.input)!r}, 'w').write('changed')"]))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads((self.root/"run.json").read_text())["status"], "input_changed")

    def test_missing_media_not_counted_as_success(self):
        result = self.cli(*self.record_args([sys.executable, "-c", "pass"]))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads((self.root/"run.json").read_text())["status"], "media_unverified")

    def test_stale_media_rejected(self):
        (self.root/"out.mp4").write_bytes(b"old")
        result = self.cli(*self.record_args([sys.executable, "-c", "raise SystemExit(0)"]))
        self.assertEqual(result.returncode, 2)
        self.assertFalse((self.root/"run.json").exists())

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg/FFprobe needed")
    def test_end_to_end_video(self):
        dest = self.root/"out.mp4"
        command = ["ffmpeg","-v","error","-f","lavfi","-i","testsrc=size=160x90:rate=10",
                   "-t","1","-pix_fmt","yuv420p","-c:v","libx264",str(dest)]
        result = self.cli(*self.record_args(command))
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads((self.root/"run.json").read_text())
        self.assertEqual(report["status"], "completed")
        self.assertEqual(report["media"]["streams"][0]["width"], 160)
        self.assertEqual(report["media"]["streams"][0]["height"], 90)
        self.assertEqual(report["media"]["duration_seconds"], 1.0)
        self.assertTrue(all(v is None for v in report["quality_review"].values()))
        self.assertEqual(report["gpu_memory"]["status"], "not_requested")


if __name__ == "__main__":
    unittest.main()
