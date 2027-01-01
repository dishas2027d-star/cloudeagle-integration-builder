"""Retake the small pictures of the screens used on the flow map. Run it after a screen changes, then run build.py.
Needs Playwright and Pillow: pip install playwright pillow"""
import io, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
from PIL import Image
from playwright.sync_api import sync_playwright
import flow
D = Path(__file__).resolve().parent.parent
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome'); page = b.new_page(viewport={'width': 1440, 'height': 1400})
    page.goto((D/'integration-builder.html').as_uri()); page.evaluate('document.fonts.ready')
    for n, (_, _, _, (w, h), _, _) in flow.SPOT.items():
        s = page.query_selector(f'.frame[aria-label^="{n} "]'); im = Image.open(io.BytesIO(s.screenshot())).convert('RGB').crop((0, 0, 1440, 1024))
        k = 2.4 if w > 200 else 2.5; im.resize((round(w*k), round(h*k)), Image.LANCZOS).save(D/'assets'/f"screen-{n.replace('.', '-')}.jpg", quality=84, optimize=True)
    b.close(); print(len(flow.SPOT), 'pictures')
