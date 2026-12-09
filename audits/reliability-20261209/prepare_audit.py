"""Create an isolated model copy and protect scientific files during the audit.

Run from any working directory. Only this audit directory is written.
The existing data/ and figures/ in the project root are read-only.
"""
from pathlib import Path
import hashlib
import json
import shutil

AUDIT = Path(__file__).resolve().parent
ROOT = AUDIT.parents[1]
SCRATCH = AUDIT / "rerun"
SCRATCH.mkdir(exist_ok=True)

for name in ["simulate.py", "innovation.py"]:
    shutil.copy2(ROOT / name, SCRATCH / name)

files = [ROOT / name for name in [
    "simulate.py", "innovation.py", "plot_paper.py", "requirements.txt"
]]
for folder in ["data", "figures"]:
    files.extend(p for p in (ROOT / folder).rglob("*") if p.is_file())

manifest = {
    p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
    for p in sorted(files)
}
(AUDIT / "original_hashes.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
    encoding="utf8",
)
print(f"Prepared {SCRATCH}; protected {len(manifest)} scientific files.")
