"""Build the local FE-003 3D viewer: one self-contained HTML file, opened from disk.

No server and no network at view time: three.js r128 and OrbitControls are read from a
local vendor directory, verified against pinned SHA256 and inlined; point clouds and
view images are embedded. Inputs are rot-<tag>-<time>.npz/.json from scene3d_probe.py.

Example:
  .venv/bin/python -I experiments/scene3d_page.py --run-dir OUT --time 938 --match 37434351 \
    --vendor ~/home.codex/tmp/vendor-three-r128 --output OUT/cancha3d-938.html
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path

import sys

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I drops the script dir
from scene3d_probe import run_files  # noqa: E402

TEMPLATE = Path(__file__).with_name("scene3d_viewer.html")
VENDOR = {  # three.js r128 (MIT): cdnjs three.js/r128/three.min.js, npm three@0.128.0 examples/js/controls
    "three.min.js": "9274bbcec8d96168626c732b5d31c775aa8cfb7eaa0599bec0c175908a2c1ce2",
    "OrbitControls.js": "02bb4ade710f3e607329e37a21f098bc3ac70eb6e33daf8a65e79f4db785e7b2",
}
MODELS = {"small": ("Small", "35 M parámetros · 0,14 GB"), "vitl": ("ViT-L", "326 M parámetros · 1,32 GB"),
          "vitl9": ("ViT-L · 9 vistas", "326 M parámetros · 1,32 GB")}
QUANT = 8000  # int16 units per median radius


def vendor_script(directory, name):
    data = (directory / name).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != VENDOR[name]:
        raise SystemExit(f"{name}: sha256 {digest} does not match pinned {VENDOR[name]}")
    return data.decode().replace("</script", "<\\/script")


def jpg(rgb, quality=78):
    ok, buf = cv2.imencode(".jpg", np.ascontiguousarray(rgb[:, :, ::-1]), [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise RuntimeError("jpeg encode failed")
    return "data:image/jpeg;base64," + base64.b64encode(buf).decode()


def depth_limits(points, mask):
    r = np.linalg.norm(points, axis=-1)
    good = mask & np.isfinite(r) & (r > 0)
    if not good.any():
        raise ValueError("No finite positive depth for display")
    return np.percentile(r[good], [2, 98]).tolist()


def depth_rgb(points, mask, limits=None):
    r = np.linalg.norm(points, axis=-1)
    lo, hi = depth_limits(points, mask) if limits is None else limits
    d = np.nan_to_num(np.clip((r - lo) / max(hi - lo, 1e-9), 0, 1))
    out = cv2.applyColorMap((255 * (1 - d)).astype(np.uint8), cv2.COLORMAP_TURBO)[:, :, ::-1].copy()
    out[~mask] = 0
    return out


def display_points(points, keep_pct=99):
    """Validate and trim a display cloud; preserve ties at the percentile boundary."""
    pts, cols, ids = points
    r = np.linalg.norm(pts, axis=1)
    good = np.isfinite(pts).all(axis=1) & np.isfinite(r) & (r > 0)
    if not good.any():
        raise ValueError("Empty or invalid 3D display cloud")
    keep = good & (r <= np.percentile(r[good], keep_pct))
    pts, cols, ids = pts[keep], cols[keep], ids[keep]
    return pts, cols, ids


def quantise(points, stride=3, keep_pct=99, reference_radius=None):
    """Use one explicit sequence reference when supplied, never silently saturate."""
    pts, cols, ids = display_points(points, keep_pct)
    s = float(np.median(np.linalg.norm(pts, axis=1))) if reference_radius is None else float(reference_radius)
    if not np.isfinite(s) or s <= 0:
        raise ValueError("Normalization reference must be finite and positive")
    encoded = np.round(pts / s * QUANT)
    if np.abs(encoded).max() > 32767:
        raise ValueError("Display coordinates exceed int16 range; refusing saturation")
    q = encoded.astype("<i2")
    return q, cols.astype(np.uint8), ids.astype(np.uint8)


def edge_mask(points, rtol=0.04):
    """True where radial distance jumps more than rtol to a 4-neighbour: silhouette edges whose
    interpolated depth scatters points along the ray ("flying pixels")."""
    r = np.linalg.norm(points, axis=-1)
    e = np.zeros(r.shape, bool)
    jx = np.abs(np.diff(r, axis=1)) > rtol * np.minimum(r[:, 1:], r[:, :-1])
    jy = np.abs(np.diff(r, axis=0)) > rtol * np.minimum(r[1:], r[:-1])
    e[:, 1:] |= jx; e[:, :-1] |= jx; e[1:] |= jy; e[:-1] |= jy
    return e


def owner_mask(points, rotations, index, fov_x_deg, width, height):
    """True where view `index` is the view whose axis is closest to the pixel's ray among all
    views that contain it. Shared centre: the ray is the point direction. One view per ray
    removes duplicated, mutually shifted copies of the same object."""
    d = points / np.maximum(np.linalg.norm(points, axis=-1, keepdims=True), 1e-12)
    tx = np.tan(np.radians(fov_x_deg / 2)); ty = tx * height / width
    best = np.full(d.shape[:-1], -np.inf); owner = np.full(d.shape[:-1], -1)
    for k, R in enumerate(rotations):
        local = d @ R  # camera -> view k
        z = local[..., 2]
        inside = (z > 0) & (np.abs(local[..., 0]) <= tx * z) & (np.abs(local[..., 1]) <= ty * z)
        better = inside & (z > best)
        best[better] = z[better]; owner[better] = k
    return owner == index


def model_block(npz, report, stride=3, reference_radius=None, reference_depth_limits=None):
    allp, allc, allv, views = [], [], [], []
    VIEWS = list(report["views"])
    rotations = [npz[f"{vn}_R"] for vn in VIEWS]
    fov = report.get("fov_x_deg", report.get("fov"))
    stats = {"edge_dropped": 0, "overlap_dropped": 0}
    for vi, vn in enumerate(VIEWS):
        pts = npz[f"{vn}_pts"].astype(np.float32)
        m, img = npz[f"{vn}_mask"], npz[f"{vn}_img"]
        limits = (reference_depth_limits or {}).get(vn) or depth_limits(pts, m)
        views.append({"name": vn, "img": jpg(img), "depth": jpg(depth_rgb(pts, m, limits)),
                      "depth_display_limits": limits, **report["views"][vn]})
        edge = edge_mask(pts) & m
        own = owner_mask(pts, rotations, vi, fov, m.shape[1], m.shape[0])
        stats["edge_dropped"] += int(edge.sum()); stats["overlap_dropped"] += int((m & ~edge & ~own).sum())
        m = m & ~edge & own
        sel = m.copy()
        sel[np.arange(sel.shape[0]) % stride != 0] = False
        sel[:, np.arange(sel.shape[1]) % stride != 0] = False
        allp.append(pts[sel]); allc.append(img[sel]); allv.append(np.full(int(sel.sum()), vi, np.uint8))
    points = (np.concatenate(allp), np.concatenate(allc), np.concatenate(allv))
    selected, _, _ = display_points(points)
    raw_median = float(np.median(np.linalg.norm(selected, axis=1)))
    radius = raw_median if reference_radius is None else reference_radius
    q, c, v = quantise(points, reference_radius=radius)
    enc = lambda a: base64.b64encode(a.tobytes()).decode()
    return {"n": int(len(q)), "cleanup": stats, "load_s": report["load_s"], "views": views,
            "normalization_radius": float(radius), "raw_median_radius": raw_median,
            "p": enc(q), "c": enc(c), "v": enc(v)}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-dir", required=True, type=Path)
    ap.add_argument("--times", required=True, help="comma-separated source seconds, as in the probe")
    ap.add_argument("--tags", default=",".join(MODELS), help="comma-separated model tags to include if present")
    ap.add_argument("--match", required=True)
    ap.add_argument("--vendor", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    a = ap.parse_args()
    times = [float(x) for x in a.times.split(",")]
    frames, view_names, references = [], None, {}
    for t in times:
        models = {}
        for tag in a.tags.split(","):
            npz_path, json_path = run_files(a.run_dir, tag, t)
            if not npz_path.exists():
                continue
            report = json.loads(json_path.read_text())
            names = list(report["views"])
            if view_names is None or len(names) > len(view_names):
                view_names = names
            name, sub = MODELS[tag]
            reference = references.get(tag, {})
            with np.load(npz_path) as arrays:
                block = model_block(arrays, report, reference_radius=reference.get("radius"),
                                    reference_depth_limits=reference.get("depth_limits"))
            if tag not in references:
                references[tag] = {"radius": block["normalization_radius"], "time": t,
                                   "depth_limits": {v["name"]: v["depth_display_limits"] for v in block["views"]}}
            models[tag] = {"name": name, "sub": sub, "reference_time_s": references[tag]["time"], **block}
        if models:
            frames.append({"t": t, "models": models})
    if not frames:
        raise SystemExit(f"no rot-<tag>-<time>.npz for {a.times} in {a.run_dir}")
    span = f"cuadro {times[0]:g} s" if len(frames) == 1 else f"{len(frames)} cuadros, {frames[0]['t']:g}–{frames[-1]['t']:g} s"
    data = {"views": view_names, "frames": frames,
            "meta": f"Partido {a.match} · {span} · {len(view_names)} rotaciones virtuales del fisheye corregido · MoGe2 · exploratorio"}
    html = (TEMPLATE.read_text()
            .replace("/*THREE*/", vendor_script(a.vendor, "three.min.js"))
            .replace("/*ORBIT*/", vendor_script(a.vendor, "OrbitControls.js"))
            .replace("/*DATA*/null", json.dumps(data, ensure_ascii=False)))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(html)
    print(json.dumps({"output": str(a.output), "frames": len(frames), "views": len(view_names), "bytes": len(html.encode())}))


if __name__ == "__main__":
    main()
