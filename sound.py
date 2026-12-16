"""Optional CapCut-style audio mixing: BGM with auto-ducking, UI SFX, and source audio."""
import math
import subprocess as sp
from pathlib import Path
import numpy as np
import soundfile as sf

SR = 48000


def _check_num(value, low=0.0, high=1.0):
    return type(value) in (int, float) and math.isfinite(value) and low <= value <= high


def settings(cfg, count):
    audio = cfg.get("audio", {})
    if not isinstance(audio, dict):
        raise ValueError("audio must be an object")
    allowed = {"bgm", "sfx", "keep_source"}
    if set(audio) - allowed:
        raise ValueError(f"Unknown audio keys: {set(audio) - allowed}")
    bgm = audio.get("bgm")
    if bgm is not None:
        if not isinstance(bgm, dict) or not isinstance(bgm.get("path"), str) or not bgm["path"].strip():
            raise ValueError("audio.bgm must have a valid path")
        if not _check_num(bgm.get("volume", 0.14), 0.0, 1.0):
            raise ValueError("Invalid audio.bgm.volume")
        if not _check_num(bgm.get("duck_db", -10.0), -30.0, 0.0):
            raise ValueError("Invalid audio.bgm.duck_db")
        if not _check_num(bgm.get("fade_in", 0.6), 0.0, 30.0) or not _check_num(bgm.get("fade_out", 1.2), 0.0, 30.0):
            raise ValueError("Invalid audio.bgm fade")
    sfx = audio.get("sfx")
    if sfx is not None:
        if not isinstance(sfx, dict):
            raise ValueError("audio.sfx must be an object")
        for k in ("tap", "transition", "spotlight"):
            v = sfx.get(k)
            if v is not None and not isinstance(v, str):
                raise ValueError(f"Invalid audio.sfx.{k}")
        if not _check_num(sfx.get("volume", 0.35), 0.0, 1.0):
            raise ValueError("Invalid audio.sfx.volume")
    keep = audio.get("keep_source")
    if keep is not None:
        valid = {str(i) for i in range(count)}
        if not isinstance(keep, dict):
            raise ValueError("audio.keep_source must be a cue map")
        for k, v in keep.items():
            if k not in valid or not _check_num(v, 0.0, 1.0):
                raise ValueError(f"Invalid audio.keep_source.{k}")
    return audio


def _resolve(path_str, work, base):
    p = Path(path_str)
    cand = (work / p) if (work / p).exists() else (base / p)
    if not cand.exists():
        raise FileNotFoundError(f"Audio file not found: {path_str}")
    return cand


def _decode(ff, path, extra_args=()):
    cmd = [str(ff), "-nostdin", "-v", "error", *map(str, extra_args),
           "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    raw = sp.check_output(cmd)
    return np.frombuffer(raw, dtype=np.float32).copy()


def _synth_sfx(kind):
    if kind == "tap":
        t = np.arange(int(SR * 0.055), dtype=np.float32) / SR
        freq = 920.0 - 500.0 * (t / 0.055)
        env = np.exp(-t * 68.0) * np.minimum(1.0, t / 0.002)
        return (0.45 * np.sin(2 * math.pi * freq * t) * env).astype(np.float32)
    if kind == "transition":
        n = int(SR * 0.22)
        t = np.arange(n, dtype=np.float32) / SR
        rng = np.random.default_rng(42)
        noise = rng.normal(0.0, 1.0, n).astype(np.float32)
        # Simple low-pass smoothing for a soft airy whoosh.
        kernel = np.ones(18, dtype=np.float32) / 18.0
        whoosh = np.convolve(noise, kernel, mode="same")
        env = np.sin(math.pi * (t / 0.22)) ** 1.5
        return (0.35 * whoosh * env).astype(np.float32)
    # spotlight
    t = np.arange(int(SR * 0.18), dtype=np.float32) / SR
    env = np.exp(-t * 20.0) * np.minimum(1.0, t / 0.004)
    tone = 0.65 * np.sin(2 * math.pi * 880.0 * t) + 0.35 * np.sin(2 * math.pi * 1320.0 * t)
    return (0.28 * tone * env).astype(np.float32)


def _load_sfx(ff, spec, kind, work, base):
    if not spec:
        return None
    if spec == "auto":
        return _synth_sfx(kind)
    return _decode(ff, _resolve(spec, work, base))


def _place(mix, clip, sample_idx, gain):
    if clip is None or sample_idx >= len(mix):
        return
    start = max(0, sample_idx)
    end = min(len(mix), start + len(clip))
    if end > start:
        mix[start:end] += clip[:end - start] * gain


def _duck_envelope(voice, duck_db):
    # Compute smooth speech activity envelope in ~20ms blocks.
    block = 960
    pad = (-len(voice)) % block
    v = np.pad(voice, (0, pad)).reshape(-1, block)
    rms = np.sqrt(np.mean(v * v, axis=1))
    active = (rms > 0.012).astype(np.float32)
    # Dilate speech activity by ~160ms on each side and smooth.
    smooth = np.convolve(active, np.ones(17, dtype=np.float32), mode="same") > 0
    target = np.where(smooth, 10.0 ** (duck_db / 20.0), 1.0).astype(np.float32)
    env = np.interp(np.arange(len(voice), dtype=np.float32),
                    np.arange(len(target), dtype=np.float32) * block + block / 2,
                    target)
    win = int(SR * 0.12)
    kernel = np.ones(win, dtype=np.float32) / win
    return np.convolve(env, kernel, mode="same")


def _atempo_chain(speed):
    # FFmpeg atempo supports [0.5, 2.0] per filter.
    parts = []
    s = speed
    while s > 2.0:
        parts.append("atempo=2.0")
        s /= 2.0
    while s < 0.5:
        parts.append("atempo=0.5")
        s *= 2.0
    parts.append(f"atempo={s:.6f}")
    return ",".join(parts)


def build_soundtrack(ff, audio_cfg, cfg, cues, rows, edits, effects, work, base, src):
    """Build soundtrack.wav if audio features are enabled; return filename to mux."""
    if not audio_cfg:
        return "narration.wav", False
    # Normalize voice first so BGM/SFX levels stay predictable.
    cmd = [str(ff), "-nostdin", "-v", "error", "-i", "narration.wav",
           "-af", "highpass=f=65,loudnorm=I=-16:TP=-1.6:LRA=9",
           "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    voice = np.frombuffer(sp.check_output(cmd), dtype=np.float32).copy()
    total = len(voice)
    mix = voice.copy()

    bgm_cfg = audio_cfg.get("bgm")
    if bgm_cfg:
        bgm = _decode(ff, _resolve(bgm_cfg["path"], work, base))
        if len(bgm) > 0:
            reps = math.ceil(total / len(bgm))
            track = np.tile(bgm, reps)[:total]
            fi = min(total, round(bgm_cfg.get("fade_in", 0.6) * SR))
            fo = min(total, round(bgm_cfg.get("fade_out", 1.2) * SR))
            if fi > 0:
                track[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
            if fo > 0:
                track[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)
            duck = _duck_envelope(voice, bgm_cfg.get("duck_db", -10.0))
            mix += track * float(bgm_cfg.get("volume", 0.14)) * duck

    sfx_cfg = audio_cfg.get("sfx")
    if sfx_cfg:
        vol = float(sfx_cfg.get("volume", 0.35))
        tap = _load_sfx(ff, sfx_cfg.get("tap"), "tap", work, base)
        trans = _load_sfx(ff, sfx_cfg.get("transition"), "transition", work, base)
        spot = _load_sfx(ff, sfx_cfg.get("spotlight"), "spotlight", work, base)
        for i, cue in enumerate(cues):
            base_idx = cue["start_frame"] * 1600
            edit = edits[i]
            if edit.get("transition"):
                _place(mix, trans, base_idx, vol)
            spec = effects.get(str(i))
            if spec and spec.get("effect") in ("pulse", "focus"):
                _place(mix, tap, base_idx + round(spec["at"] * SR), vol)
            for c in edit.get("callouts", []):
                _place(mix, tap, base_idx + round(c["start"] * SR), vol * 0.8)
            for s in edit.get("spotlights", []):
                _place(mix, spot, base_idx + round(s["start"] * SR), vol * 0.75)

    keep = audio_cfg.get("keep_source", {})
    for key, vol in keep.items():
        i = int(key)
        _, n, a, b, _ = rows[i]
        if n == "0":
            continue
        file = src / cfg["pattern"].format(id=n)
        duration = cues[i]["frames"] / 30
        speed = (b - a) / duration
        clip = _decode(ff, file, ("-ss", f"{a:.4f}", "-t", f"{b - a:.4f}"))
        if len(clip) > 0:
            # Resample/stretch with ffmpeg atempo for pitch-preserving sync.
            tmp = _atempo_chain(speed)
            cmd = [str(ff), "-nostdin", "-v", "error", "-ss", f"{a:.4f}", "-t", f"{b - a:.4f}",
                   "-i", str(file), "-af", tmp, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
            stretched = np.frombuffer(sp.check_output(cmd), dtype=np.float32).copy()
            target_len = cues[i]["frames"] * 1600
            _place(mix, stretched[:target_len], cues[i]["start_frame"] * 1600, float(vol))

    peak = float(np.max(np.abs(mix))) if total else 0.0
    if peak > 0.96:
        mix = mix * (0.96 / peak)
    sf.write("soundtrack.wav", mix, SR, subtype="PCM_16")
    return "soundtrack.wav", True
