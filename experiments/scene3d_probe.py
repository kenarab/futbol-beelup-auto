"""FE-003 exploratory probe: MoGe2 on same-center virtual rotations of one fisheye frame.

Every view shares the optical center (zero translation), so rotations add coverage
and an overlap consistency check, not parallax. Per-view points are rotated back to
the fisheye camera frame; one scale per view is aligned to the centre view on shared
rays and the remaining median disagreement is reported. Exploratory, CPU by default;
not the FE-003 GPU pilot.

Example:
  .venv/bin/python -I -W ignore experiments/scene3d_probe.py --video MATCH.mp4 --times 938,938.5 --views 9 \
    --lens experiments/configs/lens-cancha3.json --weights W/model.pt --tag vitl \
    --moge-src SRC/moge --packages PKG --out OUT
"""
import argparse
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

VIEWS = {"izquierda": (-40, 0), "lejos": (0, -22), "centro": (0, 0), "cerca": (0, 25), "derecha": (40, 0)}
DIAGONALS = {"lejos-izquierda": (-40, -22), "lejos-derecha": (40, -22), "cerca-izquierda": (-40, 25), "cerca-derecha": (40, 25)}
VIEW_SETS = {5: VIEWS, 9: {**VIEWS, **DIAGONALS}}


def rotation(view_basis, yaw_deg, pitch_deg):
    """Virtual view -> fisheye camera rotation: lens view basis, then yaw (y) and pitch (x)."""
    y, p = math.radians(yaw_deg), math.radians(pitch_deg)
    ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    rx = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
    return np.asarray(view_basis, float) @ ry @ rx


def view_rays(width, height, fov_x_deg):
    """Pinhole rays (z=1) at pixel centres of a virtual view with horizontal FOV."""
    fx = (width / 2) / math.tan(math.radians(fov_x_deg / 2))
    u, v = np.meshgrid(np.arange(width) + .5 - width / 2, np.arange(height) + .5 - height / 2)
    return np.stack([u / fx, v / fx, np.ones_like(u)], -1), fx


def fisheye_project(rays_cam, params):
    """OpenCV fisheye r = f(theta + k1 theta^3 + k2 theta^5); returns pixel x, y (pixel-centre origin) and theta."""
    rho = np.hypot(rays_cam[..., 0], rays_cam[..., 1])
    th = np.arctan2(rho, rays_cam[..., 2])
    r = params["f"] * (th + params["k1"] * th ** 3 + params.get("k2", 0.0) * th ** 5)
    s = r / np.maximum(rho, 1e-12)
    return params["cx"] + rays_cam[..., 0] * s, params["cy"] + rays_cam[..., 1] * s, th


def remap_maps(lens, rotation_matrix, rays):
    """cv2.remap maps (0-based pixel coordinates) and the in-circle validity mask."""
    lp = lens["params"]
    x, y, th = fisheye_project(rays @ rotation_matrix.T, lp)
    ok = (th < math.radians(92)) & (np.hypot(x - lp["cx"], y - lp["cy"]) < lens["circle_radius"] - 2)
    mx = np.where(ok, x - .5, -10).astype(np.float32)
    my = np.where(ok, y - .5, -10).astype(np.float32)
    return mx, my, ok


def shared_ray_scale(rays, r_view, r_centre, mask_view, mask_centre, fx, width, height):
    """Scale aligning one view to the centre view on shared rays, and median |log ratio| after it.

    `rays` are this view's rays already expressed in centre-view coordinates.
    Returns (scale, median_abs_log, shared_pixels); scale is nan below 500 shared pixels.
    """
    z = rays[..., 2]
    zs = np.where(z > 0, z, 1)
    iu = np.floor(rays[..., 0] / zs * fx + width / 2).astype(int)
    iv = np.floor(rays[..., 1] / zs * fx + height / 2).astype(int)
    inside = (z > 0) & (iu >= 0) & (iu < width) & (iv >= 0) & (iv < height) & mask_view
    iu, iv = np.clip(iu, 0, width - 1), np.clip(iv, 0, height - 1)
    shared = inside & mask_centre[iv, iu]
    n = int(shared.sum())
    if n < 500:
        return float("nan"), float("nan"), n
    ratio = r_centre[iv, iu][shared] / r_view[shared]
    scale = float(np.median(ratio))
    return scale, float(np.median(np.abs(np.log(ratio / scale)))), n


def run_files(folder, tag, t):
    """(npz, json) paths for one frame. Seconds may be fractional (938.5): extensions are
    appended to the name, never via Path.with_suffix, which would read ".5" as an extension."""
    stem = f"rot-{tag}-{t:g}"
    return folder / f"{stem}.npz", folder / f"{stem}.json"


def decode_frame(video, t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(video), "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(1024, 1024, 3)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for k in ("video", "lens", "weights", "moge-src", "packages", "out"):
        ap.add_argument(f"--{k}", required=True, type=Path)
    ap.add_argument("--times", required=True, help="comma-separated source seconds, e.g. 938,938.5")
    ap.add_argument("--views", type=int, choices=sorted(VIEW_SETS), default=5)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--fov", type=float, default=80.0)
    ap.add_argument("--width", type=int, default=518)
    ap.add_argument("--height", type=int, default=388)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--threads", type=int, default=8)
    a = ap.parse_args()

    sys.path[:0] = [str(a.packages), str(a.moge_src)]
    import cv2
    import torch
    from moge.model.v2 import MoGeModel

    lens = json.loads(a.lens.read_text())
    views = VIEW_SETS[a.views]
    rays, fx = view_rays(a.width, a.height, a.fov)
    torch.set_num_threads(a.threads)
    t0 = time.time()
    model = MoGeModel.from_pretrained(str(a.weights)).to(a.device).eval()
    load_s = time.time() - t0
    a.out.mkdir(parents=True, exist_ok=True)
    for t in [float(x) for x in a.times.split(",")]:
        run_frame(a, model, cv2, torch, lens, views, rays, fx, t, load_s)


def run_frame(a, model, cv2, torch, lens, views, rays, fx, t, load_s, frame=None):
    fish = decode_frame(a.video, t) if frame is None else frame
    res = {}
    for name, (yaw, pitch) in views.items():
        R = rotation(lens["view_basis_columns"], yaw, pitch)
        mx, my, ok = remap_maps(lens, R, rays)
        img = cv2.remap(fish, mx, my, cv2.INTER_LINEAR)
        x = torch.from_numpy(img).permute(2, 0, 1).float().div(255).to(a.device)
        t1 = time.time()
        with torch.inference_mode():
            o = model.infer(x, fov_x=a.fov, use_fp16=a.device != "cpu")
        res[name] = dict(R=R, img=img, pts=o["points"].cpu().numpy(), normal=o["normal"].cpu().numpy(),
                         mask=(o["mask"].cpu().numpy() > .5) & ok, infer_s=time.time() - t1)
        print(t, name, round(res[name]["infer_s"], 1), "s", flush=True)

    c = res["centro"]
    rc = np.linalg.norm(c["pts"], axis=-1)
    report = {"tag": a.tag, "time_s": t, "fov_x_deg": a.fov, "size": [a.width, a.height], "device": a.device,
              "load_s": round(load_s, 2), "views": {}}
    for name, r in res.items():
        rr = np.linalg.norm(r["pts"], axis=-1)
        scale, dis, n = shared_ray_scale((rays @ r["R"].T) @ c["R"], rr, rc, r["mask"], c["mask"], fx, a.width, a.height)
        entry = dict(yaw_pitch_deg=views[name], infer_s=round(r["infer_s"], 1), valid=round(float(r["mask"].mean()), 3),
                     shared_px=n, scale_to_centre=round(scale, 3) if scale == scale else None,
                     median_disagreement_pct=round(100 * (math.exp(dis) - 1), 2) if dis == dis else None)
        if scale != scale:
            scale, entry["note"] = 1.0, "no overlap with centre; unaligned"
        r["scale"] = scale
        report["views"][name] = entry
    npz_path, json_path = run_files(a.out, a.tag, t)
    # one compressed block per frame, written once (no per-view files)
    np.savez_compressed(npz_path, **{
        f"{n}_{k}": ((r["pts"] @ r["R"].T) * r["scale"]).astype(getattr(a, 'storage_dtype', np.float16)) if k == "pts" else r[k]
        for n, r in res.items() for k in ("R", "img", "pts", "mask", "normal")})
    json_path.write_text(json.dumps(report, indent=1, ensure_ascii=False))
    print(json.dumps(report, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
