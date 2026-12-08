# build_thumbs.py : the pictures of the "all slides" grid (press Esc or O in the deck).
#
# Opens the deck in a headless browser, shows every slide at its last beat, and saves img/t01.jpg, img/t02.jpg, ...
# (400 x 225). Run it again whenever slides are added, removed, reordered or redrawn; a slide without a picture
# shows its title in the grid instead.
#
#   python -m http.server 8765        (from the folder above deck/, in another terminal)
#   python build_thumbs.py [url]      (needs: pip install playwright pillow; playwright install chromium)
import io, os, sys
from playwright.sync_api import sync_playwright
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8765/deck/index.html"
OUT = os.path.join(HERE, "img")
W, H = 400, 225

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1600, "height": 900}, device_scale_factor=1)
    pg.goto(URL)
    pg.wait_for_function("window.Reveal && Reveal.isReady && Reveal.isReady()", timeout=30000)
    pg.add_style_tag(content=".reveal .controls,.reveal .progress,.as-open{display:none!important}")
    pg.evaluate("document.fonts.ready")
    n = pg.evaluate("document.querySelectorAll('.reveal .slides > section').length")
    for f in os.listdir(OUT):                       # no stale pictures of slides that no longer exist
        if len(f) == 7 and f[0] == "t" and f[1:3].isdigit() and f.endswith(".jpg") and int(f[1:3]) > n:
            os.remove(os.path.join(OUT, f))
    for i in range(n):
        pg.evaluate(f"Reveal.slide({i}, 0, -1)")
        pg.wait_for_timeout(500)                    # the figure mounts and adds its beats
        last = pg.evaluate("(() => { const fr = [...Reveal.getCurrentSlide().querySelectorAll('.fragment')]; return fr.length ? Math.max(...fr.map(x => +x.dataset.fragmentIndex || 0)) : -1; })()")
        if last >= 0:
            pg.evaluate(f"Reveal.slide({i}, 0, {last})")
        pg.wait_for_timeout(1500)                   # transitions and draw-ins finish
        im = Image.open(io.BytesIO(pg.screenshot())).convert("RGB").resize((W, H), Image.LANCZOS)
        im.save(os.path.join(OUT, f"t{i + 1:02d}.jpg"), quality=74, optimize=True)
        print(f"t{i + 1:02d}.jpg", flush=True)
    b.close()
print("done:", n, "thumbnails in", OUT)
