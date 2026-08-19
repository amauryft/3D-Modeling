#!/usr/bin/env python3
"""
Workshop environment doctor — read-only. Changes nothing, ever.

Runs on a bare interpreter: standard library only, because it has to work BEFORE
requirements.txt is installed. Do not add third-party imports to this file.

    python3 .claude/skills/workshop-setup/doctor.py
    python3 .claude/skills/workshop-setup/doctor.py --json

Exit code 0 if everything passes, 1 if any check FAILs (WARNs don't fail the run).
"""

import argparse
import glob
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

# ---------------------------------------------------------------- requirements
# pip name -> import name. These differ often enough to be worth hard-coding.
PACKAGES = {
    "trimesh": "trimesh",
    "numpy": "numpy",
    "scipy": "scipy",
    "matplotlib": "matplotlib",
    "manifold3d": "manifold3d",
    "fast-simplification": "fast_simplification",
    "numpy-stl": "stl",
    "networkx": "networkx",
    "rtree": "rtree",
    "pillow": "PIL",
}

MIN_PY = (3, 10)

BLENDER_CANDIDATES = [
    "/Applications/Blender.app/Contents/MacOS/Blender",
    "/Applications/Blender/Blender.app/Contents/MacOS/Blender",
    "/usr/local/bin/blender",
    "/usr/bin/blender",
    "/snap/bin/blender",
    "/var/lib/flatpak/exports/bin/org.blender.Blender",
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe",
    "C:/Program Files/Blender Foundation/Blender 4.2/blender.exe",
]
BLENDER_GLOBS = [
    "/Applications/Blender*.app/Contents/MacOS/Blender",
    "C:/Program Files/Blender Foundation/Blender */blender.exe",
    str(Path.home() / "Applications/Blender*.app/Contents/MacOS/Blender"),
]

results = []


def add(status, name, detail, fix=None):
    results.append({"status": status, "check": name, "detail": detail, "fix": fix})


def run(cmd, timeout=25):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()
    except Exception as e:  # noqa: BLE001
        return 127, "", str(e)


# ---------------------------------------------------------------------- checks
def check_platform():
    add("INFO", "platform",
        f"{platform.system()} {platform.release()} / {platform.machine()}; "
        f"shell={os.environ.get('SHELL', os.environ.get('COMSPEC', '?'))}")


def check_python():
    v = sys.version_info
    vs = f"{v.major}.{v.minor}.{v.micro}"
    if v[:2] < MIN_PY:
        add("FAIL", "python", f"{vs} at {sys.executable} — need >= {MIN_PY[0]}.{MIN_PY[1]}",
            "Install a newer Python, then re-run this doctor with it.")
    else:
        add("PASS", "python", f"{vs} at {sys.executable}")


def check_venv(root):
    active = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
    venv_dir = None
    for cand in (".venv", "venv"):
        if (root / cand).is_dir():
            venv_dir = root / cand
            break
    if active:
        add("PASS", "venv", f"active: {sys.prefix}")
    elif venv_dir:
        add("WARN", "venv", f"{venv_dir} exists but is NOT active in this shell",
            f"source {venv_dir.name}/bin/activate   (Windows: {venv_dir.name}\\Scripts\\activate)")
    else:
        add("WARN", "venv", "no virtualenv found; would install into the system interpreter",
            "python3 -m venv .venv && source .venv/bin/activate")


def check_packages():
    import importlib.util
    missing = []
    for pip_name, import_name in PACKAGES.items():
        try:
            found = importlib.util.find_spec(import_name) is not None
        except (ImportError, ValueError):
            found = False
        if not found:
            missing.append(pip_name)
    if missing:
        add("FAIL", "packages", f"missing: {', '.join(missing)}",
            "pip install -r requirements.txt   (see SKILL.md if PEP 668 blocks it)")
    else:
        add("PASS", "packages", f"all {len(PACKAGES)} importable")


def find_blender():
    env = os.environ.get("BLENDER_BIN")
    if env and Path(env).exists():
        return env, "BLENDER_BIN"
    which = shutil.which("blender")
    if which:
        return which, "PATH"
    for c in BLENDER_CANDIDATES:
        if Path(c).exists():
            return c, "known path"
    for g in BLENDER_GLOBS:
        hits = sorted(glob.glob(g))
        if hits:
            return hits[-1], "glob"
    return None, None


def check_blender():
    path, how = find_blender()
    if not path:
        add("FAIL", "blender", "not found on PATH or in any known install location",
            "Locate it, then: export BLENDER_BIN=/path/to/blender  (see SKILL.md step 4)")
        return
    rc, out, err = run([path, "--version"])
    ver = out.splitlines()[0].strip() if out else "version unreadable"
    if rc != 0:
        add("WARN", "blender", f"found at {path} ({how}) but --version exited {rc}: {err[:120]}",
            "Check the binary is executable and not quarantined (macOS Gatekeeper).")
        return
    if not os.environ.get("BLENDER_BIN"):
        add("WARN", "blender", f"{ver} at {path} (via {how}); BLENDER_BIN not set",
            f'export BLENDER_BIN="{path}"  — and persist it in your shell profile')
    else:
        add("PASS", "blender", f"{ver} at {path}")


def check_layout(root):
    expected = {
        "CLAUDE.md": "file",
        ".claude/skills/stl-miniature-assembly/SKILL.md": "file",
        "requirements.txt": "file",
        ".gitignore": "file",
        "notes": "dir",
        "scripts/render.py": "file",
        "scripts/blender.sh": "file",
    }
    missing = [p for p, kind in expected.items()
               if not ((root / p).is_dir() if kind == "dir" else (root / p).is_file())]
    if missing:
        add("FAIL", "layout", f"missing: {', '.join(missing)}",
            "Are you in the project root? cd there, or re-unzip the scaffold.")
    else:
        add("PASS", "layout", "all expected files present")


def check_exec_bits(root):
    bad = [p for p in ("scripts/render.py", "scripts/blender.sh")
           if (root / p).is_file() and not os.access(root / p, os.X_OK)]
    if bad:
        add("WARN", "exec bits", f"not executable: {', '.join(bad)}",
            "chmod +x scripts/render.py scripts/blender.sh")
    else:
        add("PASS", "exec bits", "scripts are executable")


def check_kits(root):
    stls = []
    for pat in ("TaU/**/*.stl", "**/*.stl"):
        stls = glob.glob(str(root / pat), recursive=True)
        if stls:
            break
    if not stls:
        add("WARN", "kits", "no .stl files found under the project root",
            "Move your kit folders in (e.g. TaU/), or skip the smoke test.")
        return
    total_gb = sum(os.path.getsize(f) for f in stls) / 1e9
    smallest = min(stls, key=os.path.getsize)
    add("PASS", "kits", f"{len(stls)} STLs, {total_gb:.2f} GB; smoke-test candidate: "
                        f"{os.path.relpath(smallest, root)}")


def check_git(root):
    if not shutil.which("git"):
        add("WARN", "git", "git not installed — optional, only needed for versioning scripts")
        return
    if not (root / ".git").is_dir():
        add("WARN", "git", "not a git repo",
            "git init   — but confirm .gitignore is working BEFORE staging (SKILL.md step 6)")
        return
    rc, out, _ = run(["git", "-C", str(root), "ls-files", "--", "*.stl", "*.blend", "*.rar"])
    tracked = [l for l in out.splitlines() if l.strip()]
    if tracked:
        add("WARN", "git", f"{len(tracked)} large binary files are TRACKED (e.g. {tracked[0]})",
            "git rm --cached <files>  or migrate to git-lfs; otherwise the repo bloats permanently")
    else:
        add("PASS", "git", "repo initialised, no large binaries tracked")


# ----------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--root", default=None, help="project root (default: cwd)")
    args = ap.parse_args()

    root = Path(args.root).resolve() if args.root else Path.cwd().resolve()
    # If run from inside the skill folder, walk up to the project root.
    if not (root / "CLAUDE.md").is_file():
        for parent in [root, *root.parents][:6]:
            if (parent / "CLAUDE.md").is_file():
                root = parent
                break

    check_platform()
    check_python()
    check_venv(root)
    check_packages()
    check_blender()
    check_layout(root)
    check_exec_bits(root)
    check_kits(root)
    check_git(root)

    failed = sum(1 for r in results if r["status"] == "FAIL")
    warned = sum(1 for r in results if r["status"] == "WARN")

    if args.json:
        print(json.dumps({"root": str(root), "results": results,
                          "failed": failed, "warned": warned}, indent=2))
    else:
        print(f"\nWorkshop doctor — root: {root}\n" + "─" * 66)
        for r in results:
            mark = {"PASS": "✓", "FAIL": "✗", "WARN": "!", "INFO": "·"}[r["status"]]
            print(f" {mark} {r['check']:<12} {r['detail']}")
            if r["fix"]:
                print(f" {'':<15}→ {r['fix']}")
        print("─" * 66)
        print(f" {failed} failed, {warned} warnings\n")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
