"""Frame-check episode.html: screenshot key scene times for visual review.
Usage: python framecheck.py  (writes frames/*.png)"""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
OUT = HERE / "frames"; OUT.mkdir(exist_ok=True)
url = (HERE / "episode.html").as_uri() + "?render=1"

TIMES = {"hook": 2.0, "recap": 20.0, "method": 45.0, "chart": 75.0,
         "lag": 95.0, "costs": 125.0, "sizing": 160.0, "stress": 190.0,
         "verdict": 215.0, "cta": 242.0}

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None,
                          args=["--disable-dev-shm-usage", "--disable-gpu", "--no-sandbox"])
    pg = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
    pg.goto(url)
    pg.wait_for_function("typeof window.seek === 'function'")
    pg.wait_for_timeout(1200)  # fonts
    for name, t in TIMES.items():
        pg.evaluate("(t) => window.seek(t)", t)
        pg.wait_for_timeout(150)
        pg.screenshot(path=str(OUT / f"{name}.png"))
        print(f"  {name} @ {t}s")
    b.close()
print("wrote", OUT)
