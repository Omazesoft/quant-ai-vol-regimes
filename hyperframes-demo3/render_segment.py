"""Render one frame-range segment of episode.html -> segment mp4 (silent).

The full 250s episode (~7,504 frames) takes ~35 min to render, longer than a
single background exec survives, so the render is split into segments that
are concatenated afterwards. Usage:
  python render_segment.py --start 0 --end 599 --out seg00.mp4
Frames are inclusive. Screenshots are JPEG q92 (3x faster than PNG here;
visually identical after the x264 crf-19 encode) and decoded straight into
the writer, same as render_episode.py.
"""
import argparse
import os
from pathlib import Path
import io, re
import imageio.v2 as imageio
import imageio_ffmpeg
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
FPS, W, H, CHUNK = 30, 1920, 1080, 200

ap = argparse.ArgumentParser()
ap.add_argument("--start", type=int, required=True)
ap.add_argument("--end", type=int, required=True)
ap.add_argument("--out", type=str, required=True)
args = ap.parse_args()

url = (HERE / "episode.html").as_uri() + "?render=1"
out = HERE / args.out
writer = imageio.get_writer(str(out), fps=FPS, codec="libx264", macro_block_size=None,
                            ffmpeg_params=["-pix_fmt", "yuv420p", "-crf", "19"])
print(f"rendering frames {args.start}..{args.end} ({args.end - args.start + 1} frames)", flush=True)
with sync_playwright() as p:
    i = args.start
    while i <= args.end:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None,
                              args=["--disable-dev-shm-usage", "--disable-gpu", "--no-sandbox"])
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        pg.goto(url)
        pg.wait_for_function("typeof window.seek === 'function'")
        pg.wait_for_timeout(700)  # fonts
        end = min(i + CHUNK - 1, args.end)
        for j in range(i, end + 1):
            pg.evaluate("(t) => window.seek(t)", j / FPS)
            jpg = pg.screenshot(clip={"x": 0, "y": 0, "width": W, "height": H},
                                type="jpeg", quality=92)
            writer.append_data(imageio.imread(io.BytesIO(jpg)))
            if j % 150 == 0:
                print(f"  {j}/{args.end}", flush=True)
        b.close()
        i = end + 1
writer.close()
print("wrote", out, flush=True)
