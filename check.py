"""Check a rendered guide against its timeline, metadata and narration."""
import argparse
import json
from pathlib import Path
import subprocess
import wave


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def seconds(value):
    h, m, s = value.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def probe(path):
    raw = subprocess.check_output([
        "tools/ffmpeg/ffprobe.exe", "-v", "error", "-show_streams",
        "-show_chapters", "-of", "json", str(path)
    ])
    return json.loads(raw)


def check(project):
    cfg = json.loads((project / "project.json").read_text(encoding="utf-8-sig"))
    movie = project.parent / (cfg["slug"] + ".mp4")
    cues = json.loads((project / "cues.json").read_text(encoding="utf8"))
    timeline = (project / "timeline.txt").read_text(encoding="utf-8-sig").splitlines()
    lines = [line.split("|", 1)[1] for line in timeline if "|" in line]
    blocks = movie.with_suffix(".srt").read_text(encoding="utf-8-sig").strip().split("\n\n")
    require(len(lines) == len(cues) == len(blocks) > 0, "Cue count mismatch")
    info = probe(movie)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    audio = next(s for s in info["streams"] if s["codec_type"] == "audio")
    require((video["width"], video["height"], video["avg_frame_rate"]) ==
            (1920, 1080, "30/1"), "Unexpected resolution or frame rate")
    require(audio["sample_rate"] == "48000" and
            abs(float(video["duration"]) - float(audio["duration"])) < .1,
            "Audio format or duration mismatch")
    titles = [line[1:] for line in timeline if line.startswith("#")]
    require([c["tags"]["title"] for c in info["chapters"]] == titles, "Chapter mismatch")
    cursor = 0
    with wave.open(str(project / "narration.wav")) as track:
        require(track.getframerate() == 48000 and track.getnchannels() == 1,
                "Unexpected narration format")
        for i, (cue, block, text) in enumerate(zip(cues, blocks, lines)):
            msg = f"Check cue {i}"
            require(cue["start_frame"] == cursor and cue["id"] == i, msg)
            clip = probe(project / f"part{i:03}.mp4")["streams"][0]
            require(int(clip["nb_frames"]) == cue["frames"], msg)
            index, span, *caption = block.splitlines()
            start, end = map(seconds, span.split(" --> "))
            require(int(index) == i + 1 and 1 <= len(caption) <= 2 and
                    " ".join(caption) == cue["text"] == text, msg)
            onset = cursor / 30 + cue["delay"]
            cursor += cue["frames"]
            require(abs(start - onset + .08) <= .001 and
                    onset + cue["speech"] <= end + .001 <= cursor / 30, msg)
            data = track.readframes(cue["frames"] * 1600)
            left = round(cue["delay"] * 48000) * track.getsampwidth()
            right = left + round(cue["speech"] * 48000) * track.getsampwidth()
            require(not any(data[:left]) and any(data[left:right]) and
                    not any(data[right:]), msg)
        require(cursor * 1600 == track.getnframes(), "Narration length mismatch")
    require(cursor == int(video["nb_frames"]), "Final frame count mismatch")
    print(f"OK {len(cues)} cues, {cursor} frames, {len(titles)} chapters")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    check(parser.parse_args().project.resolve())
