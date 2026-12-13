import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageOps


ROOT = Path(__file__).resolve().parent
FFMPEG = ROOT / "tools/ffmpeg/ffmpeg.exe"
FFPROBE = FFMPEG.with_name("ffprobe.exe")
VIDEOS = {".mov", ".mp4", ".m4v", ".mkv", ".webm", ".avi", ".mts"}
IMAGES = {".png", ".jpg", ".jpeg", ".webp"}
SIZE = (224, 126)


def preview(path, when):
    data = subprocess.check_output([
        str(FFMPEG), "-nostdin", "-v", "error", "-ss", f"{when:.3f}", "-i", str(path),
        "-map", "0:v:0", "-vf", "scale=224:126:force_original_aspect_ratio=decrease",
        "-frames:v", "1", "-f", "image2pipe", "-c:v", "mjpeg", "pipe:1",
    ], stderr=subprocess.PIPE)
    with Image.open(BytesIO(data)) as frame:
        return frame.convert("RGB")


def inspect(item, source):
    number, path = item
    row = {
        "id": f"S{number:03}", "file": path.relative_to(source).as_posix(),
        "kind": "image" if path.suffix.lower() in IMAGES else "video",
        "duration_s": "", "width": "", "height": "", "audio": "",
        "preview_a_s": "", "preview_b_s": "", "status": "ok",
    }
    images = []
    try:
        if row["kind"] == "image":
            with Image.open(path) as image:
                frame = ImageOps.exif_transpose(image)
                row["width"], row["height"] = frame.size
                images.append(ImageOps.contain(frame.convert("RGB"), SIZE))
            return row, images

        parsed = json.loads(subprocess.check_output([
            str(FFPROBE), "-v", "error", "-show_entries",
            "format=duration:stream=codec_type,width,height:stream_side_data=rotation",
            "-of", "json", str(path),
        ], stderr=subprocess.PIPE))
        video = next(s for s in parsed["streams"] if s["codec_type"] == "video")
        width, height = video["width"], video["height"]
        rotation = next((s["rotation"] for s in video.get("side_data_list", []) if "rotation" in s), 0)
        if abs(rotation) % 180 == 90:
            width, height = height, width
        seconds = float(parsed["format"]["duration"])
        row.update(
            duration_s=f"{seconds:.3f}", width=width, height=height,
            audio="yes" if any(s["codec_type"] == "audio" for s in parsed["streams"]) else "no",
        )
        times = [min(0.35, seconds * 0.12), seconds * 0.55]
        for key, when in zip(("preview_a_s", "preview_b_s"), times):
            row[key] = f"{when:.3f}"
            images.append(preview(path, when))
    except (subprocess.CalledProcessError, OSError, ValueError, KeyError, StopIteration):
        row["status"] = "check source or preview manually"
    return row, images


def write_sheets(out, entries):
    per_page = 18
    for start in range(0, len(entries), per_page):
        page_entries = entries[start:start + per_page]
        page = Image.new("RGB", (1476, 176 * ((len(page_entries) + 2) // 3)), "#0F2238")
        draw = ImageDraw.Draw(page)
        for i, (row, previews) in enumerate(page_entries):
            x, y = (i % 3) * 492 + 14, (i // 3) * 176 + 10
            for j, frame in enumerate(previews):
                left = x + j * (SIZE[0] + 8) + (SIZE[0] - frame.width) // 2
                page.paste(frame, (left, y + (SIZE[1] - frame.height) // 2))
            draw.text(
                (x, y + 132), f"{row['id']}   {Path(row['file']).name}"[:76],
                fill="white", font_size=15,
            )
            duration = f"{row['duration_s']} s" if row["duration_s"] else row["kind"]
            times = f"{row['preview_a_s']} / {row['preview_b_s']} s" if row["preview_a_s"] else ""
            draw.text((x, y + 151), f"{duration}    {times}    {row['status']}",
                      fill="#B1C9E0", font_size=12)
        page.save(out / f"contact-{start // per_page + 1:02}.jpg", quality=88)


def main():
    parser = argparse.ArgumentParser(description="Index footage and create review sheets locally.")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source, out = args.source.resolve(), args.output.resolve()
    if not source.is_dir() or out == source or source in out.parents:
        parser.error("Use an existing source directory and an output directory outside it.")
    if out.exists() and any(out.iterdir()):
        parser.error("Choose an empty inventory directory.")
    files = sorted(
        (p for p in source.rglob("*") if p.is_file() and p.suffix.lower() in VIDEOS | IMAGES),
        key=lambda p: p.relative_to(source).as_posix().casefold(),
    )
    if not files:
        parser.error("No supported video or image files found.")
    out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=1) as pool:
        entries = list(pool.map(lambda item: inspect(item, source), enumerate(files, 1)))
    with (out / "sources.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(entries[0][0]))
        writer.writeheader()
        writer.writerows(row for row, _ in entries)
    write_sheets(out, entries)
    print(f"{len(entries)} files indexed in {out}")


if __name__ == "__main__":
    main()

