"""Optional guide effects. All animation uses the existing 30 fps cue clock."""
import math


def settings(cfg, count):
    effects = cfg.get("motion", {})
    if not isinstance(effects, dict):
        raise ValueError("motion must map cue numbers to effects")
    for key, spec in effects.items():
        if key not in {str(i) for i in range(count)} or not isinstance(spec, dict):
            raise ValueError(f"Invalid motion cue {key}")
        kind = spec.get("effect")
        if kind == "orbit" and set(spec) == {"effect"}:
            continue
        fields = {"effect", "x", "y", "at"}
        if kind == "focus":
            fields.add("zoom")
        if kind not in ("focus", "pulse") or set(spec) - fields:
            raise ValueError(f"Invalid motion effect or fields at cue {key}")
        for field, low, high in (("x", 0, 1), ("y", 0, 1), ("at", 0, math.inf),
                                 ("zoom", 1, 1.3)):
            value = spec.get(field, 1.12 if field == "zoom" else None)
            if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
                raise ValueError(f"Invalid motion.{key}.{field}")
    return effects


def circle(label, start, end, x, y, size, color, alpha, tags):
    # Cubic circle in local ASS coordinates, anchored at its top left.
    r = size
    d = round(.552285 * r)
    path = (f"m {r} 0 b {r+d} 0 {2*r} {r-d} {2*r} {r} "
            f"{2*r} {r+d} {r+d} {2*r} {r} {2*r} "
            f"{r-d} {2*r} 0 {r+d} 0 {r} 0 {r-d} {r-d} 0 {r} 0")
    label(start, end, rf"\an7\pos({x-r:.2f},{y-r:.2f})\p1\shad0\bord0"
          rf"\1c&H{color}&\3c&H{color}&\alpha&H{alpha:02X}&" + tags, path)


def animate(label, spec, frames, card, portrait, index):
    """Write vector accents below captions and return the camera filter."""
    if spec is None:
        return ""
    kind = spec["effect"]
    if card != (kind == "orbit"):
        raise ValueError(f"Use orbit on cards and pulse/focus on footage at cue {index}")
    if card:
        # Follow the existing concentric arcs on the right of the title.
        for f in range(frames):
            u = f / (frames - 1)
            for j, radius in enumerate((246, 384, 522)):
                angle = math.radians(240 - 120 * (.5 - .5 * math.cos(math.pi * u)))
                if j == 1:
                    angle = math.radians(360) - angle
                for k in range(6):
                    theta = angle + (-1 if j == 1 else 1) * k * .018
                    x = 1640 + radius * math.cos(theta)
                    y = 488 + radius * math.sin(theta)
                    color = "D5E469" if j != 1 else "FFBB70"
                    if k == 0:
                        circle(label, f/30, (f+1)/30, x, y, 17, color, 95, r"\blur14")
                    circle(label, f/30, (f+1)/30, x, y, 7-k, color, k*40, r"\blur1")
        return ""

    at = round(spec["at"] * 30)
    if at >= frames:
        raise ValueError(f"Motion time outside cue {index} ({frames/30:.2f}s)")
    x, y = spec["x"], spec["y"]
    px, py = (1312 + 608*x if portrait else 1920*x), 1080*y
    for f in range(max(0, at-4), min(frames, at+24)):
        u = (f-at+4)/28
        radius = round(25 + 54 * (1-(1-u)**3))
        opacity = min(1, u*7) * (1-u*u)
        for border, blur, strength in ((10, 9, .65), (3, 1, 1)):
            circle(label, f/30, (f+1)/30, px, py, radius, "D5E469",
                   round(255*(1-opacity*strength)), rf"\1a&HFF&\bord{border}\blur{blur}")
    if kind == "pulse":
        return ""

    # Scale about the tap itself so the screen and highlight stay registered.
    ramp = min(18, at, frames-1-at-8)
    if ramp < 6:
        raise ValueError(f"Focus needs 0.2s before and 0.5s after tap at cue {index}")
    amount = 1 - 1/spec.get("zoom", 1.12)
    phase = f"clip(min(in-{at-ramp},{at+8+ramp}-in)/{ramp},0,1)"
    crop = f"({amount:.9f}*(1-cos(PI*{phase}))/2)"
    corners = []
    for j in range(4):
        for axis, dim, anchor, edge in (("x", "W", x, j%2), ("y", "H", y, j//2)):
            corners.append(f"{axis}{j}='{dim}*({edge}+({anchor-edge:.9f})*{crop})'")
    return ",perspective=eval=frame:interpolation=cubic:" + ":".join(corners)
