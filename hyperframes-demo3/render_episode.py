"""Render episode.html -> episode_final.mp4 (with narration).

Renders in chunks, restarting Chromium each chunk so it doesn't exhaust memory on
low-RAM machines (the single-session render crashes around ~750 frames on 8 GB).
Muxes narration_full.m4a at the end. Run: python render_episode.py"""
import os
from pathlib import Path
import io, re, subprocess
import imageio.v2 as imageio
import imageio_ffmpeg
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
FPS, W, H, CHUNK = 30, 1920, 1080, 200
url = (HERE / "episode.html").as_uri() + "?render=1"
silent = HERE / "episode_silent.mp4"
final = HERE / "episode_final.mp4"
total = float(re.search(r"TOTAL\s*=\s*([\d.]+)",
                        (HERE / "episode_timeline.js").read_text()).group(1))
n = round(FPS * total)

writer = imageio.get_writer(str(silent), fps=FPS, codec="libx264", macro_block_size=None,
                            ffmpeg_params=["-pix_fmt", "yuv420p", "-crf", "19"])
print(f"rendering {n} frames ({total:.1f}s) in chunks of {CHUNK}", flush=True)
with sync_playwright() as p:
    i = 0
    while i <= n:
        # Point Playwright at the working headless Chrome; the bundled
        # Chromium is not installed in this venv (no `playwright install`).
        b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None,
                              args=["--disable-dev-shm-usage", "--disable-gpu", "--no-sandbox"])
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        pg.goto(url)
        pg.wait_for_function("typeof window.seek === 'function'")
        pg.wait_for_timeout(700)  # fonts
        end = min(i + CHUNK - 1, n)
        for j in range(i, end + 1):
            pg.evaluate("(t) => window.seek(t)", j / FPS)
            png = pg.screenshot(clip={"x": 0, "y": 0, "width": W, "height": H})
            writer.append_data(imageio.imread(io.BytesIO(png)))
            if j % 150 == 0:
                print(f"  {j}/{n}", flush=True)
        b.close()
        i = end + 1
writer.close()
print("frames done; muxing narration...", flush=True)

FF = imageio_ffmpeg.get_ffmpeg_exe()
subprocess.run([FF, "-y", "-i", str(silent), "-i", str(HERE / "narration_full.m4a"),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", str(final)], check=True)
print("wrote", final, flush=True)
