"""Small real MP4 fixtures for reproducible desktop/CI checks."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_animatic_manifest import validate
from media_probe import audio_digest, intervals, measure, probe_still, probe_video, validate_measurement


def video(path, seconds, width=320, height=180, source="testsrc2"):
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-nostdin", "-y", "-f", "lavfi",
                    "-i", f"{source}=size={width}x{height}:rate=12:duration={seconds}",
                    "-f", "lavfi", "-i", f"sine=frequency=430:sample_rate=48000:duration={seconds}",
                    "-c:a", "aac", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-preset", "ultrafast", "-threads", "2", "-movflags", "+faststart", str(path)],
                   check=True)


def still(path, n):
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "lavfi",
                    "-i", f"color=c=0x{n*235423:06x}:s=160x90", "-frames:v", "1",
                    "-threads", "1", str(path)], check=True)


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj), encoding="utf-8")


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not shutil.which("ffprobe") or not shutil.which("ffmpeg"):
            raise RuntimeError("media acceptance tests require ffprobe and ffmpeg")
        td = tempfile.TemporaryDirectory(prefix="叙幕 fixture ")
        cls.addClassCleanup(td.cleanup)
        cls.root = Path(td.name)
        cls.board = cls.root / "02_story/storyboard.json"
        shots = [dict(shot_id=f"S{i+1:02}", start=t, duration=end-t)
                 for i, (t, end) in enumerate(zip([0,2,4,6,8,12,14],[2,4,6,8,12,14,18]))]
        dump(cls.board, {"shots": shots})
        cls.doc = json.loads((ROOT / "templates/animatic_manifest.example.json").read_text("utf-8-sig"))
        for i, seg in enumerate(cls.doc["segments"]):
            video(cls.root / seg["file"], seg["end_s"]-seg["start_s"], width=320+i*16)
        for j, f in enumerate(cls.doc["key_stills"]):
            still(cls.root / f, j+1)
        cls.opening = cls.root / cls.doc["segments"][0]["file"]
        cls.portrait = cls.root / "竖屏 full.mp4"
        video(cls.portrait, 18, 180, 320)
        cls.real_metrics = measure(cls.opening, cls.board, "sample")

    def test_all_preview_files_decoded(self):
        self.assertEqual([], validate(self.doc, self.root)[0])

    def test_preview_rejects_mismatched_roles_and_count(self):
        doc = deepcopy(self.doc)
        doc["segments"][2].update(role="opening", shots=["S07"])
        doc["key_stills"] = []
        self.assertGreaterEqual(len(validate(doc, self.root)[0]), 3)

    def test_duplicate_decoded_content(self):
        doc = deepcopy(self.doc)
        repeated = self.root / "copy.mp4"
        shutil.copyfile(self.root / doc["segments"][2]["file"], repeated)
        doc["segments"][3]["file"] = repeated.name
        repeated_still = self.root / "copy.png"
        shutil.copyfile(self.root / doc["key_stills"][0], repeated_still)
        doc["key_stills"][-1] = repeated_still.name
        errors = validate(doc, self.root)[0]
        self.assertEqual(2, sum("duplicate decoded" in e for e in errors), errors)

    def test_nonmedia_and_truncated_frames(self):
        fake = self.root / "test.mp4"
        fake.write_text("README" * 5000, encoding="ascii")
        with self.assertRaises(ValueError):
            probe_video(fake)
        raw = self.opening.read_bytes()
        fake.write_bytes(raw[:len(raw)//2])
        with self.assertRaises(ValueError):
            probe_video(fake)
        fake_image = self.root / "fake.png"
        fake_image.write_bytes(raw)
        with self.assertRaises(ValueError):
            probe_still(fake_image)

    def test_no_truncation_after_80_and_no_skipped_shots(self):
        many = self.root / "81 shots.json"
        dump(many, {"shots": [dict(shot_id=str(i), start_s=i*18/81, duration_s=18/81) for i in range(81)]})
        data = measure(self.portrait, many)
        self.assertEqual(81, len(data["shot_motion"]))
        self.assertEqual(80, len(data["boundary_metrics"]))
        self.assertEqual([36,64], data["sample_size"])
        self.assertTrue(data["ffprobe"]["has_audio"])

    def test_signed_scope_and_wrong_end(self):
        metrics = self.real_metrics
        self.assertEqual(5, len(metrics["shot_motion"]))
        self.assertEqual(4, len(metrics["boundary_metrics"]))
        self.assertEqual([], validate_measurement(metrics, self.opening, self.board, "sample"))
        self.assertTrue(validate_measurement(metrics, self.opening, self.board, "full"))
        self.assertTrue(validate_measurement(metrics, self.portrait, self.board, "sample"))
        wrong_board = self.root / "changed.json"
        wrong_board.write_bytes(self.board.read_bytes() + b" ")
        self.assertTrue(validate_measurement(metrics, self.opening, wrong_board, "sample"))
        with self.assertRaises(ValueError):
            measure(self.opening, self.board, "full")
        with self.assertRaises(ValueError):
            measure(self.portrait, self.board, "full", "64x36")

    def test_stale_measurement_content(self):
        invalid = deepcopy(self.real_metrics)
        invalid["shot_motion"][2]["motion_energy"] = 0.9
        invalid["summary"]["moving_shot_ratio"] = 0.25
        invalid["boundary_metrics"].pop()
        errors = validate_measurement(invalid, self.opening, self.board, "sample")
        self.assertEqual(3, len(errors), errors)
        self.assertTrue(validate_measurement({}, self.opening, self.board, "sample"))

    def test_invalid_ranges(self):
        with self.assertRaises(ValueError):
            intervals({"shots": [{"shot_id":"X","start":0,"duration":float("nan")}]})
        with self.assertRaises(ValueError):
            intervals({"shots": [{"shot_id":"X","start":1,"duration":2}]})
        with self.assertRaises(ValueError):
            intervals({"shots": [{"shot_id":"X","start":0,"duration":1},
                                 {"shot_id":"X","start":1,"duration":2}]})

    def test_audio_variants(self):
        flags = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(self.opening)]
        remux = self.root / "remux.mp4"
        muted = self.root / "mute.mp4"
        other = self.root / "other.mp4"
        subprocess.run(flags + ["-c", "copy", "-metadata", "title=Variant B", str(remux)], check=True)
        subprocess.run(flags + ["-an", "-c:v", "copy", str(muted)], check=True)
        subprocess.run(flags + ["-c:v", "copy", "-af", "volume=0.75", "-c:a", "aac", str(other)], check=True)
        source = audio_digest(self.opening)
        self.assertEqual(64, len(source))
        self.assertEqual(source, audio_digest(remux))
        self.assertEqual("", audio_digest(muted))
        self.assertNotEqual(source, audio_digest(other))

    def test_nonmoving_and_silent_fallbacks(self):
        static = self.root / "static.mp4"
        video(static, 12, source="color")
        self.assertFalse(probe_video(static)["has_motion"])
        with self.assertRaises(ValueError):
            measure(static, self.board, "sample")


if __name__ == "__main__":
    unittest.main()
