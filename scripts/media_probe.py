"""Decode local video evidence and reproduce per-shot measurements (Python stdlib)."""
import hashlib
import json
import math
import statistics
import subprocess
from fractions import Fraction
from pathlib import Path

VERSION = "2.4.0"


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def number(value, name):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return value


def _run(cmd, timeout=600):
    run = subprocess.run(cmd, capture_output=True, timeout=timeout)
    if run.returncode or run.stderr:
        detail = run.stderr.decode("utf-8", "replace").strip()[:500]
        raise ValueError(f"{cmd[0]} failed ({run.returncode}): {detail}")
    return run.stdout


def _metadata(path):
    p = Path(path).resolve(strict=True)
    if not p.is_file() or not p.stat().st_size:
        raise ValueError(f"empty or missing file: {p}")
    doc = json.loads(_run(["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe",
                           "-show_streams", "-show_format", "-of", "json", str(p)], 60))
    videos = [s for s in doc["streams"] if s["codec_type"] == "video"
              and not s.get("disposition", {}).get("attached_pic")]
    if len(videos) != 1:
        raise ValueError(f"expected a single video stream: {path}")
    stream = videos[0]
    audio = next((s for s in doc["streams"] if s["codec_type"] == "audio"), None)
    if min(stream["width"], stream["height"]) < 1:
        raise ValueError("invalid video dimensions")
    return p, stream, audio, doc["format"]


def _sampling(size, width, height):
    if size is None:
        ratio = 64 / max(width, height)
        return max(1, round(width * ratio)), max(1, round(height * ratio))
    if isinstance(size, str):
        size = [int(x) for x in size.lower().split("x")]
    if (not isinstance(size, (list, tuple)) or len(size) != 2
            or any(type(x) is not int or x < 1 or x > 256 for x in size)):
        raise ValueError("invalid sample size, expected WIDTHxHEIGHT (long side 64–256)")
    w, h = size
    if max(w, h) < 64 or abs(w * height - h * width) > max(width, height) * .51:
        raise ValueError("sample size must preserve the source aspect ratio")
    return w, h


def _decode(path, stream, filters, pixel_format, audio=False, still=False):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-err_detect", "explode",
           "-protocol_whitelist", "file,pipe", "-threads", "3", "-filter_threads", "1",
           "-noautorotate", "-i", str(path), "-map", f"0:{stream['index']}", "-an",
           "-vf", filters, "-pix_fmt", pixel_format, "-fps_mode", "passthrough"]
    if still:
        cmd += ["-frames:v", "2"]
    cmd += ["-f", "rawvideo", "pipe:1"]
    if audio:
        cmd += ["-map", "0:a:0", "-f", "null", "-"]
    return _run(cmd)


def probe_still(path):
    p, v, audio, fmt = _metadata(path)
    if (p.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
            or v.get("codec_name") not in {"png", "mjpeg", "webp", "bmp"} or audio):
        raise ValueError(f"expected a real static image: {path}")
    raw = _decode(p, v, "scale=96:96:flags=area", "rgb24", still=True)
    if len(raw) != 96 * 96 * 3:
        raise ValueError(f"expected one decoded still: {path}")
    return {"width": v["width"], "height": v["height"],
            "visual_sha256": hashlib.sha256(raw).hexdigest()}


def _video(path, size):
    p, v, audio, fmt = _metadata(path)
    if "mp4" not in fmt.get("format_name", "").split(",") or p.suffix.lower() != ".mp4":
        raise ValueError(f"expected an MP4 container: {path}")
    width, height = v["width"], v["height"]
    if any(float(item.get("rotation", 0)) % 360 for item in v.get("side_data_list", [])):
        raise ValueError("bake rotation into the rendered frames before measurement")
    fps = float(Fraction(v["avg_frame_rate"]))
    duration = float(v["duration"])
    if not (math.isfinite(duration) and duration > 0 and fps > 0):
        raise ValueError("video stream has no positive duration or frame rate")
    if abs(float(v.get("start_time", 0))) > 1/fps + 1e-5:
        raise ValueError("video must start at the project time origin")
    w, h = _sampling(size, width, height)
    if duration * fps * w * h > 256 * 1024**2:
        raise ValueError("decoded sample exceeds 256 MiB; reduce --size or check the media duration")
    # MP4 delivery is CFR. Do not invent frames when decoding corrupt or short files.
    raw = _decode(p, v, f"scale={w}:{h}:flags=area", "gray", audio=bool(audio))
    count, leftover = divmod(len(raw), w*h)
    if leftover or count < 2:
        raise ValueError("empty, partial or single-frame video")
    if (v.get("nb_frames") and count != int(v["nb_frames"])) or abs(count - duration*fps) > 1.001:
        raise ValueError(f"decoded frame count {count} contradicts video stream")
    if abs(Fraction(v["r_frame_rate"]) / Fraction(v["avg_frame_rate"]) - 1) > .005:
        raise ValueError("variable frame rate is unsuitable for frame-indexed review; render CFR")
    if audio and (float(audio.get("duration", 0)) <= 0 or int(audio.get("nb_frames", 0)) < 1):
        raise ValueError("audio stream has no samples")
    frames = [memoryview(raw)[i:i+w*h] for i in range(0, len(raw), w*h)]
    stats = {"duration_s": round(duration, 6), "fps": round(fps, 6), "width": width,
             "height": height, "frame_count": count, "has_audio": audio is not None,
             "audio_duration_s": round(float(audio["duration"]), 6) if audio else None,
             "audio_rate": int(audio["sample_rate"]) if audio else None,
             "has_motion": any(a != frames[0] for a in frames[1:]),
             "visual_sha256": hashlib.sha256(raw).hexdigest()}
    return stats, frames, w, h


def probe_video(path):
    return _video(path, None)[0]


def intervals(storyboard):
    shots = storyboard.get("shots")
    if not isinstance(shots, list) or not shots:
        raise ValueError("storyboard.shots array missing or empty")
    seen, rows = set(), []
    for shot in shots:
        sid = shot.get("shot_id")
        if not isinstance(sid, str) or not sid.strip() or sid in seen:
            raise ValueError(f"invalid or duplicate shot_id {sid}")
        seen.add(sid)
        start = number(shot.get("start_s", shot.get("start")), sid + ".start_s")
        length = shot.get("duration_s", shot.get("duration"))
        end = shot.get("end_s", shot.get("end"))
        if length is not None:
            computed = start + number(length, sid + ".duration_s")
            if end is not None and abs(computed - number(end, sid + ".end_s")) > .00101:
                raise ValueError(f"{sid}: duration and end disagree")
            end = computed
        end = number(end, sid + ".end_s")
        if start < 0 or start >= end or abs(start - (rows[-1][2] if rows else 0)) > .00101:
            raise ValueError(f"{sid}: shot timeline must be positive and contiguous from 0")
        rows.append((sid, start, end))
    return rows


def _diff(a, b):
    return sum(abs(x-y) for x, y in zip(a, b)) / (len(a)*255.0)


def _hist(a, b):
    diff = [0] * 16
    for x, y in zip(a, b):
        diff[x // 16] += 1
        diff[y // 16] -= 1
    return 1 - sum(map(abs, diff)) / (2*len(a))


def measure(video_path, storyboard_path, scope="full", size=None):
    if scope not in ("sample", "full"):
        raise ValueError("scope must be sample or full")
    board = Path(storyboard_path).read_bytes()
    rows = intervals(json.loads(board.decode("utf-8-sig")))
    if scope == "sample":
        rows = rows[:5]
    video_hash = file_sha256(video_path)
    meta, frames, w, h = _video(video_path, size)
    fps = meta["fps"]
    if abs(rows[-1][2] - meta["duration_s"]) * fps > 1.001:
        raise ValueError(f"{scope} video duration differs from expected end {rows[-1][2]} by >1 frame")
    if not meta["has_motion"]:
        raise ValueError("no decoded visual change across the video")
    motion, boundaries = [], []
    for i, (sid, start, end) in enumerate(rows):
        first = round(start * fps)
        stop = round(rows[i+1][1] * fps) if i+1 < len(rows) else len(frames)
        if first < 0 or stop > len(frames) or stop-first < 2:
            raise ValueError(f"{sid}: fewer than two valid decoded frames")
        if i:
            a, b = frames[first-1], frames[first]
            boundaries.append({"from_shot": rows[i-1][0], "to_shot": sid,
                               "cut_time_s": round(start, 6), "first_frame": first,
                               "pixel_diff_mean": round(_diff(a, b), 6),
                               "hist_similarity": round(_hist(a, b), 6)})
        # ~8 evenly spaced samples per second, always including both ends.
        n = min(stop-first-1, max(2, math.ceil((end-start)*8)))
        indices = [first + round(j*(stop-first-1)/n) for j in range(n+1)]
        diffs = [_diff(frames[a], frames[b]) for a,b in zip(indices, indices[1:])]
        energy = statistics.mean(diffs)
        motion.append({"shot_id": sid, "start_s": round(start, 6), "duration_s": round(end-start, 6),
                       "sample_frames": indices, "motion_energy": round(energy, 6),
                       "peak_motion": round(max(diffs), 6), "moving_proxy": energy >= .004})
    if file_sha256(video_path) != video_hash or Path(storyboard_path).read_bytes() != board:
        raise ValueError("media or storyboard changed during measurement")
    return {
        "schema_version": VERSION, "scope": scope, "video": Path(video_path).name,
        "video_sha256": video_hash, "storyboard_sha256": hashlib.sha256(board).hexdigest(),
        "video_size_bytes": Path(video_path).stat().st_size, "ffprobe": meta, "sample_size": [w,h],
        "shot_count": len(rows), "shot_motion": motion, "boundary_metrics": boundaries,
        "summary": {"shot_count": len(rows),
                    "moving_shot_ratio": round(statistics.mean(m["moving_proxy"] for m in motion), 6),
                    "mean_motion_energy": round(statistics.mean(m["motion_energy"] for m in motion), 6),
                    "boundary_count": len(boundaries),
                    "boundary_pixel_diff_mean": round(statistics.mean(b["pixel_diff_mean"] for b in boundaries), 6) if boundaries else None,
                    "boundary_hist_similarity_mean": round(statistics.mean(b["hist_similarity"] for b in boundaries), 6) if boundaries else None},
        "notes": "Sampled visual change and planned boundaries only. Independent review must verify subject motion, causality, legibility and actual cuts."
    }


def validate_measurement(data, video_path, storyboard_path, scope):
    if not isinstance(data, dict) or not data:
        return ["empty measured_metrics"]
    try:
        if data.get("scope") != scope or data.get("schema_version") != VERSION:
            return ["measured_metrics version or scope mismatch"]
        if data.get("video_sha256") != file_sha256(video_path):
            return ["measured_metrics video_sha256 mismatch"]
        if data.get("storyboard_sha256") != file_sha256(storyboard_path):
            return ["measured_metrics storyboard_sha256 mismatch"]
        expected = measure(video_path, storyboard_path, scope, data.get("sample_size"))
        def canonical(value):
            return json.dumps(value, sort_keys=True, allow_nan=False)
        return [f"measured_metrics.{k} differs from decoded media"
                for k, v in expected.items() if k != "notes" and canonical(data.get(k)) != canonical(v)]
    except Exception as exc:
        return [f"cannot validate measurement: {exc}"]

def audio_digest(path):
    """Fingerprint decoded mono PCM, ignoring mux and container metadata."""
    p, _, audio, _ = _metadata(path)
    if audio is None:
        return ""
    pcm = _run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-err_detect", "explode",
                "-protocol_whitelist", "file,pipe", "-i", str(p), "-map", "0:a:0", "-vn",
                "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", "-f", "s16le", "pipe:1"])
    if not pcm or len(pcm) % 2:
        raise ValueError(f"empty or incomplete PCM: {p}")
    return hashlib.sha256(pcm).hexdigest()
