"""Prepare a separate edit of the same footage using another local voice."""
import argparse
import json
import shutil
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("project", type=Path)
parser.add_argument("destination", type=Path)
parser.add_argument("--voice", required=True)
args = parser.parse_args()
src, dst = args.project.resolve(), args.destination.resolve()
cfg = json.loads((src / "project.json").read_text(encoding="utf-8-sig"))
slug = dst.name + "-full-hd"
for ext in (".mp4", ".srt"):
    out = dst.parent / (slug + ext)
    if out.exists():
        parser.error(f"Output already exists: {out}")
if not (src / "timeline.txt").is_file() or dst.exists():
    parser.error("Provide an existing project and a new destination folder")
cfg.update(voice=args.voice, slug=slug)
dst.mkdir(parents=True)
for name in ("timeline.txt", "breaks.json"):
    if (src / name).is_file():
        shutil.copyfile(src / name, dst / name)
(dst / "project.json").write_text(
    json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
)
print(dst)
