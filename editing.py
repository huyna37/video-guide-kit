"""Optional CapCut-style editing layers for the 1920x1080 guide renderer."""
import hashlib
import math
from pathlib import Path

GRADES = {
    "natural": "",
    "vivid": ",eq=contrast=1.055:saturation=1.17",
    "soft": ",eq=contrast=0.96:saturation=0.9:brightness=0.015",
    "warm": ",colorbalance=rs=0.04:gs=0.01:bs=-0.04,eq=saturation=1.06",
    "cool": ",colorbalance=rs=-0.04:gs=0.0:bs=0.05,eq=contrast=1.03",
    "mono": ",hue=s=0",
}
OPTIONS = {
    "transition": ("wipe", "shutter", "slide", "dissolve", "zoom"),
    "caption": ("pop", "rise", "sweep", "karaoke", "glow"),
    "grade": GRADES,
}
BANNER_POSITIONS = ("bottom-left", "top-left", "top-right")
CALLOUT_DIRS = ("up", "down", "left", "right")


def _check_num(value, low=0.0, high=1.0):
    return type(value) in (int, float) and math.isfinite(value) and low <= value <= high


def _validate_box_list(value, key, field):
    if not isinstance(value, list):
        raise ValueError(f"Expected list at edit.{key}.{field}")
    fields = {"x", "y", "w", "h", "start", "end"}
    for spot in value:
        if (not isinstance(spot, dict) or set(spot) != fields or
                any(type(v) not in (int, float) or not math.isfinite(v) for v in spot.values()) or
                not 0 <= spot["start"] < spot["end"] or
                any(not 0 <= spot[a] < spot[a] + spot[b] <= 1 for a, b in (("x", "w"), ("y", "h")))):
            raise ValueError(f"Invalid {field} at cue {key}")


def _validate_callouts(value, key):
    if not isinstance(value, list):
        raise ValueError(f"Expected list at edit.{key}.callouts")
    required = {"x", "y", "text", "start", "end"}
    allowed = required | {"dir"}
    for item in value:
        if (not isinstance(item, dict) or not required <= set(item) or set(item) - allowed or
                not _check_num(item["x"]) or not _check_num(item["y"]) or
                not _check_num(item["start"], 0, math.inf) or
                not _check_num(item["end"], 0, math.inf) or
                item["start"] >= item["end"] or
                not isinstance(item["text"], str) or not item["text"].strip()):
            raise ValueError(f"Invalid callout at cue {key}")
        if "dir" in item and item["dir"] not in CALLOUT_DIRS:
            raise ValueError(f"Invalid callout dir at cue {key}")


def _validate_banners(value, key):
    if not isinstance(value, list):
        raise ValueError(f"Expected list at edit.{key}.banners")
    required = {"title", "start", "end"}
    allowed = required | {"subtitle", "position"}
    for item in value:
        if (not isinstance(item, dict) or not required <= set(item) or set(item) - allowed or
                not isinstance(item["title"], str) or not item["title"].strip() or
                not _check_num(item["start"], 0, math.inf) or
                not _check_num(item["end"], 0, math.inf) or
                item["start"] >= item["end"]):
            raise ValueError(f"Invalid banner at cue {key}")
        if "subtitle" in item and not isinstance(item["subtitle"], str):
            raise ValueError(f"Invalid banner subtitle at cue {key}")
        if "position" in item and item["position"] not in BANNER_POSITIONS:
            raise ValueError(f"Invalid banner position at cue {key}")


def _validate_overlays(value, key):
    if not isinstance(value, list):
        raise ValueError(f"Expected list at edit.{key}.overlays")
    fields = {"path", "x", "y", "w", "start", "end"}
    for item in value:
        if (not isinstance(item, dict) or set(item) != fields or
                not isinstance(item["path"], str) or not item["path"].strip() or
                not _check_num(item["x"]) or not _check_num(item["y"]) or
                not _check_num(item["w"], 0.01, 1.0) or item["x"] + item["w"] > 1.0 or
                not _check_num(item["start"], 0, math.inf) or
                not _check_num(item["end"], 0, math.inf) or
                item["start"] >= item["end"]):
            raise ValueError(f"Invalid overlay at cue {key}")


def settings(cfg, count):
    edits = cfg.get("edit", {})
    if not isinstance(edits, dict):
        raise ValueError("edit must be a cue map")
    valid = {str(i) for i in range(count)}
    for key, edit in edits.items():
        if key not in valid or not isinstance(edit, dict):
            raise ValueError(f"Invalid edit cue {key}")
        for field, value in edit.items():
            if field == "spotlights":
                _validate_box_list(value, key, field)
            elif field == "callouts":
                _validate_callouts(value, key)
            elif field == "banners":
                _validate_banners(value, key)
            elif field == "overlays":
                _validate_overlays(value, key)
            elif field not in OPTIONS or not isinstance(value, str) or value not in OPTIONS[field]:
                raise ValueError(f"Invalid edit.{key}.{field}")
    return [edits.get(str(i), {}) for i in range(count)] + [{}]


def caption_style(style, mode, portrait, seconds):
    if mode == "rise":
        x, y = (656, 948) if portrait else (960, 950)
        return rf"\move({x},{y+28},{x},{y},0,230)\fs{47 if portrait else 52}"
    if mode == "pop":
        return style + (r"\fscx88\fscy88\t(0,140,0.6,\fscx104\fscy104)"
                        r"\t(140,260,\fscx100\fscy100)")
    if mode in ("sweep", "karaoke"):
        base = style + r"\1c&HD5E469&\2c&HFFFFFF&"
        if mode == "sweep":
            return base + rf"\kf{max(1, round(seconds * 100))}"
        return base
    if mode == "glow":
        return style + r"\3c&H97612B&\bord6\blur3\t(0,220,\3c&H20170E&\bord3.5\blur0.6)"
    return style


def caption_text(caption, mode, seconds):
    if mode != "karaoke":
        return caption
    lines = caption.split("\n")
    words = [w for line in lines for w in line.split()]
    if not words:
        return caption
    total_cs = max(len(words), round(seconds * 100))
    weights = [max(1, len(w)) for w in words]
    total_w = sum(weights)
    durations = [max(1, round(total_cs * w / total_w)) for w in weights]
    durations[-1] = max(1, total_cs - sum(durations[:-1]))
    idx = 0
    out_lines = []
    for line in lines:
        parts = []
        for word in line.split():
            parts.append(rf"{{\kf{durations[idx]}}}{word}")
            idx += 1
        out_lines.append(" ".join(parts))
    return "\n".join(out_lines)


def polygon(label, start, end, points, color, tags=""):
    path = "m " + " l ".join(f"{x} {y}" for x, y in points)
    label(start, end, rf"\an7\pos(0,0)\p1\bord0\shad0\c&H{color}&" + tags, path)


def _draw_spotlights(label, edit, duration, portrait, card, index):
    previous = 0
    for s in edit.get("spotlights", []):
        a, b = s["start"], s["end"]
        if card or a < previous or b > duration or b - a < .2:
            raise ValueError(f"Check spotlight order, length and footage at cue {index}")
        previous = b
        left, width = (1312, 608) if portrait else (0, 1920)
        x, y = left + round(width * s["x"]), round(1080 * s["y"])
        right, bottom = left + round(width * (s["x"] + s["w"])), round(1080 * (s["y"] + s["h"]))
        fade = r"\fad(100,100)"
        polygon(label, a, b, [(left, 0), (1920, 0), (1920, 1080), (left, 1080)], "211004",
                rf"\alpha&H65&\iclip({x},{y},{right},{bottom})" + fade)
        polygon(label, a, b, [(x, y), (right, y), (right, bottom), (x, bottom), (x, y)],
                "D5E469", r"\1a&HFF&\3c&HD5E469&\bord3\blur1" + fade)


def _draw_callouts(label, edit, duration, portrait, card, index):
    for item in edit.get("callouts", []):
        a, b = item["start"], item["end"]
        if card or b > duration or b - a < .2:
            raise ValueError(f"Check callout timing at cue {index}")
        left, width = (1312, 608) if portrait else (0, 1920)
        px = left + round(width * item["x"])
        py = round(1080 * item["y"])
        direction = item.get("dir")
        if not direction:
            direction = "up" if py < 240 else "down"
        dx, dy = {"up": (0, 88), "down": (0, -88), "left": (110, 0), "right": (-110, 0)}[direction]
        tx = max(left + 160, min(1920 - 160, px + dx))
        ty = max(90, min(860, py + dy))
        vx, vy = px - tx, py - ty
        dist = max(1.0, math.hypot(vx, vy))
        ux, uy = vx / dist, vy / dist
        nx, ny = -uy, ux
        tip_x, tip_y = round(px - ux * 14), round(py - uy * 14)
        base_x, base_y = round(tip_x - ux * 18), round(tip_y - uy * 18)
        fade = r"\fad(100,100)"
        # Arrow shaft + head
        shaft = [(round(tx + nx * 2), round(ty + ny * 2)),
                 (round(base_x + nx * 2), round(base_y + ny * 2)),
                 (round(base_x - nx * 2), round(base_y - ny * 2)),
                 (round(tx - nx * 2), round(ty - ny * 2))]
        head = [(tip_x, tip_y),
                (round(base_x + nx * 10), round(base_y + ny * 10)),
                (round(base_x - nx * 10), round(base_y - ny * 10))]
        polygon(label, a, b, shaft, "D5E469", fade)
        polygon(label, a, b, head, "D5E469", fade)
        # Badge + text
        text = item["text"].strip()
        bw = max(160, min(420, len(text) * 18 + 44))
        bh = 52
        bx0 = max(left + 16, min(1920 - 16 - bw, tx - bw // 2))
        by0 = max(24, min(860 - bh, ty - bh // 2))
        polygon(label, a, b, [(bx0, by0), (bx0 + bw, by0), (bx0 + bw, by0 + bh), (bx0, by0 + bh)],
                "2B190A", r"\alpha&H18&\3c&HD5E469&\bord2.5" + fade)
        label(a, b, rf"\an5\pos({bx0 + bw // 2},{by0 + bh // 2})\fs28\b1\c&HFFFFFF&\bord0\shad0" + fade, text)


def _draw_banners(label, edit, duration, portrait, index):
    for item in edit.get("banners", []):
        a, b = item["start"], item["end"]
        if b > duration or b - a < .2:
            raise ValueError(f"Check banner timing at cue {index}")
        pos = item.get("position", "bottom-left")
        sub = item.get("subtitle", "").strip()
        title = item["title"].strip()
        bw = max(360, min(680, max(len(title), len(sub)) * 18 + 64))
        bh = 94 if sub else 60
        if pos == "top-right":
            x0, y0 = 1920 - bw - 56, 110
        elif pos == "top-left":
            x0, y0 = 56, 110
        else:
            x0, y0 = 56, (760 if not portrait else 740)
        fade = r"\fad(140,140)"
        polygon(label, a, b, [(x0, y0), (x0 + bw, y0), (x0 + bw, y0 + bh), (x0, y0 + bh)],
                "2B190A", r"\alpha&H1E&\3c&H97612B&\bord1.5" + fade)
        polygon(label, a, b, [(x0, y0), (x0 + 8, y0), (x0 + 8, y0 + bh), (x0, y0 + bh)],
                "D5E469", fade)
        if sub:
            label(a, b, rf"\an4\pos({x0 + 26},{y0 + 30})\fs32\b1\c&HFFFFFF&\bord0\shad0" + fade, title)
            label(a, b, rf"\an4\pos({x0 + 26},{y0 + 66})\fs24\c&HD5E469&\bord0\shad0" + fade, sub)
        else:
            label(a, b, rf"\an4\pos({x0 + 26},{y0 + bh // 2})\fs32\b1\c&HFFFFFF&\bord0\shad0" + fade, title)


def highlights(label, edit, duration, portrait, card, index):
    _draw_spotlights(label, edit, duration, portrait, card, index)
    _draw_callouts(label, edit, duration, portrait, card, index)
    _draw_banners(label, edit, duration, portrait, index)


def resolve_overlays(edit, duration, work, base, index):
    """Return resolved PiP overlay specs and a cache key for render.py."""
    items = []
    hashes = []
    for item in edit.get("overlays", []):
        if item["end"] > duration or item["end"] - item["start"] < .2:
            raise ValueError(f"Check overlay timing at cue {index}")
        raw = Path(item["path"])
        candidate = (work / raw) if (work / raw).exists() else (base / raw)
        if not candidate.exists():
            raise FileNotFoundError(f"Overlay not found at cue {index}: {item['path']}")
        items.append((candidate, item))
        hashes.append(hashlib.sha256(candidate.read_bytes()).hexdigest())
    return items, "|".join(hashes)


def transition(label, mode, frames, incoming, available):
    """Cover the cut with matching outgoing and incoming panels inside silent margins."""
    if not mode:
        return
    count = min(10, math.floor(available * 30 + 1e-6))
    if count < 3:
        raise ValueError("Transition needs 0.1s clear of captions on each side of the cut")
    for i in range(count):
        f = i if incoming else frames - count + i
        a, b = f / 30, (f + 1) / 30
        u = (i if incoming else i + 1) / count
        t = (1 - math.cos(math.pi * u)) / 2
        if mode == "dissolve":
            alpha = round(255 * (t if incoming else 1 - t))
            polygon(label, a, b, [(0, 0), (1920, 0), (1920, 1080), (0, 1080)],
                    "311B09", rf"\alpha&H{alpha:02X}&")
            continue
        if mode == "zoom":
            s = (1 - t) if incoming else t
            w, h = round(960 * s), round(540 * s)
            if w > 0 and h > 0:
                polygon(label, a, b, [(960 - w, 540 - h), (960 + w, 540 - h),
                                      (960 + w, 540 + h), (960 - w, 540 + h)],
                        "311B09", r"\3c&HD5E469&\bord4")
            continue
        for offset, color in ((104, "D5E469"), (68, "97612B"), (0, "311B09")):
            pad = -offset if incoming else offset
            if mode == "wipe":
                x = round(2400 * t) - 240 + pad
                edge = 2160 if incoming else -240
                polygon(label, a, b, [(edge, 0), (x + 120, 0), (x - 120, 1080), (edge, 1080)], color)
            elif mode == "slide":
                x = round(1920 * t) + pad
                edge = 1920 if incoming else 0
                polygon(label, a, b, [(edge, 0), (x, 0), (x, 1080), (edge, 1080)], color)
            else:
                y = round(660 * t) - 120 + pad if not incoming else round(660 * (1 - t)) - 120 + offset
                if y > 0:
                    for top, bottom in ((0, y), (1080 - y, 1080)):
                        polygon(label, a, b, [(0, top), (1920, top), (1920, bottom), (0, bottom)], color)
