#!/usr/bin/env python3
"""Write a non-installing, bounded local capability inventory before choosing a timeline."""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import subprocess
import sys

if __package__:
    from .scan_references import VERSION, load, save
else:
    from scan_references import VERSION, load, save

PACKAGES = {"three": "threejs", "hyperframes": "hyperframes", "remotion": "remotion",
            "gsap": "gsap", "postprocessing": "postprocessing", "kinetograph": "kinetograph",
            "@remotion/renderer": "remotion_renderer"}
SKIP = {".git", ".svn", "venv", ".venv", "__pycache__", "cache", "renders", "node_modules", "dist",
        "03_preview", "07_qa", "08_export", "$recycle.bin", "system volume information"}


def version(command):
    """Only for installed PATH tools or explicitly selected trusted executables/modules."""
    try:
        env = os.environ.copy()
        for key in ("NODE_OPTIONS", "NODE_PATH", "NODE_REPL_EXTERNAL_MODULE"):
            env.pop(key, None)
        run = subprocess.run(list(map(str, command)), capture_output=True, stdin=subprocess.DEVNULL,
                             timeout=12, encoding="utf8", errors="replace", env=env,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        lines = (run.stdout or run.stderr).strip().splitlines()
        msg = lines[0][:180] if lines else ""
        if run.returncode == 0 and msg:
            return {"status": "verified", "version": msg}
        return {"status": "failed", "error": msg or f"exit={run.returncode}"}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"status": "failed", "error": str(exc)[:180]}


def discover(roots, notes, max_dirs=5000, depth=6):
    """Find node modules and portable tools, without recursing through package trees."""
    count = 0
    visited = set()
    for root in roots:
        if not root.is_dir():
            notes.append("not searched: " + str(root))
            continue
        for base, dirs, files in os.walk(root, followlinks=False,
                                         onerror=lambda exc: notes.append(str(exc)[:180])):
            folder = Path(base)
            if folder in visited:
                dirs[:] = []
                continue
            visited.add(folder)
            count += 1
            if count > max_dirs:
                notes.append(f"search capped at {max_dirs} directories")
                return
            if "node_modules" in dirs or folder.name == "node_modules":
                yield "node_modules", folder if folder.name == "node_modules" else folder / "node_modules"
            for name in files:
                if name.casefold() in ("blender.exe", "blender"):
                    yield "blender", folder / name
                if name.casefold() in ("chrome-headless-shell.exe", "chrome-headless-shell"):
                    yield "chrome_headless", folder / name
            if len(folder.relative_to(root).parts) >= depth or folder.name == "node_modules":
                dirs[:] = []
            else:
                dirs[:] = sorted(n for n in dirs if not n.startswith(".") and n.casefold() not in SKIP
                                 and not getattr(folder / n, "is_junction", lambda: False)())


def inspect(project, search_roots=(), blender=None, verify_three=None):
    project = Path(project).resolve()
    if not project.is_dir():
        raise ValueError("project directory must exist")
    notes = []
    tools = {key: [] for key in ("node", "ffmpeg", "ffprobe", "blender", "chrome_headless", "fframes",
                                "videoflow", *PACKAGES.values())}
    seen = set()

    def add(name, location, source, details):
        location = Path(location).resolve()
        identity = (name, location)
        if identity not in seen:
            seen.add(identity)
            tools[name].append(dict(path=str(location), source=source, **details))

    def modules(directory, source):
        for package, tool in PACKAGES.items():
            p = directory / package / "package.json"
            if not p.is_file():
                continue
            try:
                meta = load(p)
                if meta.get("name") != package or not meta.get("version"):
                    raise ValueError("unexpected package name or version")
                add(tool, p, source, dict(status="manifest_read", version=meta["version"]))
            except (OSError, ValueError, AttributeError) as exc:
                notes.append(f"{p}: {exc}")

    for name, flag in (("node", "--version"), ("ffmpeg", "-version"), ("ffprobe", "-version"),
                       ("blender", "--version"), ("fframes", "--version")):
        path = shutil.which(name)
        if path:
            add(name, path, "PATH", version([path, flag]))
    for name in ("hyperframes", "videoflow", "kinetograph", "remotion", "chrome-headless-shell"):
        path = shutil.which(name)
        if path:
            add(name if name != "chrome-headless-shell" else "chrome_headless", path, "PATH", dict(status="candidate"))
    if blender:
        binary = Path(blender).resolve()
        if not binary.is_file() or binary.name.casefold() not in ("blender", "blender.exe"):
            raise ValueError("--blender must point to a trusted Blender executable")
        add("blender", binary, "explicit", version([binary, "--background", "--factory-startup", "--disable-autoexec", "--version"]))
    if verify_three:
        lib = Path(verify_three).resolve()
        meta = load(lib / "package.json")
        if meta["name"] != "three":
            raise ValueError("--verify-three must be a trusted three package directory")
        js = lib / "build" / "three.module.js"
        node = shutil.which("node")
        if node and js.is_file():
            out = version([node, "--input-type=module", "-e",
                           "const m=await import(process.argv[1]); console.log('Three r'+m.REVISION)", js.as_uri()])
            add("threejs", js, "explicit module import", out)
        else:
            notes.append("explicit Three test needs Node and build/three.module.js")
    for parent in (project, *project.parents):
        modules(parent / "node_modules", "project resolution")
    cache = os.environ.get("npm_config_cache")
    npm = Path(cache) if cache else (Path(os.environ["LOCALAPPDATA"]) / "npm-cache"
                                   if "LOCALAPPDATA" in os.environ else Path.home() / ".npm")
    roots = [project] + [Path(root).resolve() for root in search_roots]
    for path in (npm / "_npx", Path.home() / ".cache" / "hyperframes" / "chrome"):
        if path.is_dir():
            roots.append(path)
    for kind, path in discover(roots, notes):
        if kind == "node_modules":
            modules(path, "local inventory")
        else:
            add(kind, path, "local inventory", dict(status="candidate"))
    return dict(schema_version=VERSION, project_root=str(project),
                checked_at=datetime.now(timezone.utc).isoformat(), tools=tools,
                search_roots=[str(root) for root in roots], depth=6, max_directories=5000,
                warnings=notes, not_found_in_scope=[key for key, value in tools.items() if not value],
                interpretation="candidate 仅发现文件，manifest_read 仅读清单，verified 仅通过对应版本或导入测试。"
                               "空列表只表示指定范围未发现。均不能证明镜头效果、WebGL 支持或渲染速度。")


def check(project):
    """Reject stale or cross-project capability inventories. Never execute paths from JSON."""
    project = Path(project).resolve()
    entry = load(project / "02_story/capabilities.json")
    if entry["schema_version"] != VERSION or Path(entry["project_root"]) != project:
        raise ValueError("capabilities belong to a different project/version")
    if datetime.fromisoformat(entry["checked_at"]).tzinfo is None:
        raise ValueError("checked_at requires a timezone")
    tools = entry["tools"]
    if not isinstance(tools, dict) or "threejs" not in tools or "blender" not in tools:
        raise ValueError("missing local engine inventory")
    for name, records in tools.items():
        if not isinstance(records, list):
            raise ValueError("expected a list of discoveries for " + name)
        for record in records:
            path = Path(record["path"])
            if not path.is_absolute() or not path.is_file():
                raise ValueError("rerun probe: missing tool " + str(path))
            status = record["status"]
            if status not in ("candidate", "manifest_read", "failed", "verified"):
                raise ValueError("unknown discovery status: " + str(status))
            if status in ("manifest_read", "verified") and not record.get("version"):
                raise ValueError("missing version evidence for " + name)
            if status == "manifest_read" and load(path).get("version") != record["version"]:
                raise ValueError("rerun probe: package version changed")
    if set(entry["not_found_in_scope"]) != {k for k, v in tools.items() if not v}:
        raise ValueError("inconsistent not_found_in_scope")
    for name in ("ffmpeg", "ffprobe"):
        binary = shutil.which(name)
        if not binary or not any(r["status"] == "verified" and Path(r["path"]) == Path(binary).resolve()
                                 for r in tools.get(name, [])):
            raise ValueError("rerun probe: " + name + " not verified at current PATH")
    return entry


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("project", type=Path)
    ap.add_argument("--search-root", action="append", type=Path, default=[],
                    help="additional trusted workspace to inventory (repeatable, no autoexecution)")
    ap.add_argument("--check", action="store_true", help="verify saved capabilities without rewriting")
    ap.add_argument("--blender", type=Path, help="explicit trusted Blender binary for --version")
    ap.add_argument("--verify-three", type=Path, help="explicit trusted three package directory for Node import")
    args = ap.parse_args()
    try:
        if args.check:
            check(args.project)
            print("OK: project capabilities checked")
            return 0
        result = inspect(args.project, args.search_root, args.blender, args.verify_three)
        out = args.project.resolve() / "02_story/capabilities.json"
        save(out, result)
        print("Wrote", out)
        for key, records in result["tools"].items():
            for r in records:
                print(key, r["status"], r.get("version", ""), r["path"])
        for message in result["warnings"]:
            print("Note:", message)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
