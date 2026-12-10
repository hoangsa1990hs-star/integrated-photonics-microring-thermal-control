"""Verify or explicitly refresh the tracked-file SHA-256 manifest."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "FILE_MANIFEST.json"

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify():
    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))
    seen = set()
    for entry in entries:
        name = entry["file"]
        path = (ROOT / name).resolve()
        if name in seen or not path.is_relative_to(ROOT) or name == MANIFEST.name:
            raise ValueError(f"Invalid manifest entry: {name}")
        seen.add(name)
        if not path.is_file() or path.stat().st_size != entry["bytes"] or digest(path) != entry["sha256"]:
            raise ValueError(f"File differs from manifest: {name}")
    print(f"Verified {len(entries)} tracked files against FILE_MANIFEST.json.")
    return len(entries)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Refresh after reviewing and staging intended changes.")
    args = parser.parse_args()
    if args.write:
        result = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], check=True, capture_output=True)
        names = sorted(set(result.stdout.decode("utf-8").strip("\0").split("\0")) - {MANIFEST.name})
        entries = []
        for name in names:
            path = ROOT / name
            if not path.is_file():
                raise ValueError(f"Stage deletions before refreshing the manifest: {name}")
            entries.append({"file": name, "bytes": path.stat().st_size, "sha256": digest(path)})
        MANIFEST.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    verify()

if __name__ == "__main__":
    main()
