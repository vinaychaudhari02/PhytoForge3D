"""Offline, bounded silhouette fitting. No network access or model weights."""

import argparse
import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

from .agent import solve
from .engine import grow
from .export import export
from .spec import LIMITS, read

SIZE = (256, 128)


def normalize(mask):
    box = mask.getbbox()
    if not box:
        raise ValueError("Empty silhouette")
    crop = mask.crop(box)
    if min(crop.size) < 3:
        raise ValueError("Silhouette too small")
    width = round(120 * crop.width / crop.height)
    if not 2 <= width <= 252:
        raise ValueError("Expected a single upright plant")
    out = Image.new("L", SIZE)
    out.paste(crop.resize((width, 120), Image.Resampling.NEAREST), ((256 - width) // 2, 4))
    return out


def target(path, mode, roi=None):
    with Image.open(path) as photo:
        if photo.width * photo.height > 24000000:
            raise ValueError("Image exceeds 24 MP")
        im = ImageOps.exif_transpose(photo).convert("RGBA")
        if roi:
            x, y, w, h = roi
            if min(x, y) < 0 or min(w, h) <= 0 or x + w > 1 or y + h > 1:
                raise ValueError("ROI must fit inside the image")
            im = im.crop(
                (
                    round(x * im.width),
                    round(y * im.height),
                    round((x + w) * im.width),
                    round((y + h) * im.height),
                )
            )
        im.thumbnail((1024, 1024))
    if mode == "alpha":
        mask = im.getchannel("A").point(lambda p: 255 if p >= 128 else 0)
    elif mode == "mask":
        mask = im.convert("L").point(lambda p: 255 if p >= 128 else 0)
    else:
        # Simple excess green/yellow cue for green plants against a neutral dark backdrop.
        mask = Image.new("L", im.size)
        mask.putdata(
            [
                255 if g - b > 16 and g > 48 and g > 0.69 * r else 0
                for r, g, b, a in (
                    im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata()
                )
            ]
        )
        mask = mask.filter(ImageFilter.MedianFilter(3))
    fraction = mask.histogram()[255] / (im.width * im.height)
    if not 0.002 < fraction < 0.88:
        raise ValueError("Unusable foreground. Supply an isolated mask.")
    return normalize(mask)


def project(mesh, azimuth, elevation):
    a = math.radians(azimuth)
    e = math.radians(elevation)
    points = {
        name: [
            (
                x * math.cos(a) + y * math.sin(a),
                -z * math.cos(e) + (x * math.sin(a) - y * math.cos(a)) * math.sin(e),
            )
            for x, y, z in m.vertices
        ]
        for name, m in mesh.items()
    }
    xs = [x for ps in points.values() for x, y in ps]
    ys = [y for ps in points.values() for x, y in ps]
    scale = 360 / max(1e-8, max(ys) - min(ys))
    mid = (max(xs) + min(xs)) / 2
    top = min(ys)
    if scale * (max(xs) - min(xs)) > 756:
        raise ValueError("Model too wide for upright view")
    mask = Image.new("L", (768, 384))
    draw = ImageDraw.Draw(mask)
    for name, m in mesh.items():
        uv = [
            (round(384 + (x - mid) * scale), round(12 + (y - top) * scale)) for x, y in points[name]
        ]
        for face in m.faces:
            draw.polygon([uv[i] for i in face], fill=255)
    return normalize(mask)


def iou(a, b):
    return ImageChops.darker(a, b).histogram()[255] / ImageChops.lighter(a, b).histogram()[255]


def search(p, goal, seed, angles, elevation, rounds):
    def score(q, angle):
        return iou(goal, project(grow(q, seed), angle, elevation))

    choices = [(score(p, a), a) for a in angles]
    best, angle = max(choices)
    result = dict(p)
    history = []
    for i in range(rounds):
        changed = False
        for key, step in [
            ("leaf_length_cm", 0.20 * p["leaf_length_cm"]),
            ("leaf_angle_deg", 12),
            ("droop_deg", 20),
            ("leaf_width_cm", 0.2 * p["leaf_width_cm"]),
        ]:
            if key in p["locked"]:
                continue
            lo, hi = LIMITS[key]
            candidates = []
            for sign in (-1, 1):
                value = round(result[key] + sign * step / (2**i), 5)
                if lo <= value <= hi:
                    q = {**result, key: value}
                    try:
                        s = score(q, angle)
                    except ValueError:
                        continue
                    candidates.append((s, value))
            if not candidates:
                continue
            s, value = max(candidates)
            if s > best + 1e-6:
                history.append({"field": key, "before": result[key], "after": value, "score": s})
                result[key] = value
                best = s
                changed = True
        if not changed:
            break
    return result, {
        "start": choices[0][0],
        "orientation_search": choices,
        "azimuth": angle,
        "elevation": elevation,
        "actions": history,
        "proposed_iou": best,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("profile", type=Path)
    cli.add_argument("image", type=Path)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--mode", choices=["mask", "alpha", "chroma"], default="mask")
    cli.add_argument("--roi", nargs=4, type=float, metavar=("X", "Y", "W", "H"))
    cli.add_argument("--seed", type=int, default=42)
    cli.add_argument("--azimuth", nargs="+", type=float, default=[0, 45, 90, 135])
    cli.add_argument("--elevation", type=float, default=0)
    cli.add_argument("--rounds", type=int, choices=[1, 2, 3], default=2)
    cli.add_argument("--blend", action="store_true")
    args = cli.parse_args()
    if (
        len(args.azimuth) > 12
        or any(not -360 <= v <= 360 for v in args.azimuth)
        or not -80 <= args.elevation <= 80
    ):
        cli.error("Use up to 12 azimuths and elevation within ±80 degrees")
    p = read(args.profile)
    goal = target(args.image, args.mode, args.roi)
    fitted, report = search(p, goal, args.seed, args.azimuth, args.elevation, args.rounds)
    poses, qa = solve(fitted, args.seed, rounds=0)
    report.update(
        original=p,
        geometry=qa,
        mode=args.mode,
        roi=args.roi,
        reference_sha256=hashlib.sha256(args.image.read_bytes()).hexdigest(),
    )
    # Screen out weak fits. This is a workflow threshold, not a biological accuracy target.
    accepted = (
        qa["status"] == "passed"
        and report["proposed_iou"] >= 0.5
        and report["proposed_iou"] > max(x[0] for x in report["orientation_search"]) + 1e-6
    )
    report["status"] = "candidate" if accepted else "review"
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "fit.json").write_text(json.dumps(report, indent=2))
    print(report["status"], round(report["start"], 4), round(report["proposed_iou"], 4))
    if accepted:
        (args.out / "profile.json").write_text(json.dumps(fitted, indent=2))
        export(poses, args.out, args.blend)
    else:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
