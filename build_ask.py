# build_ask.py : the slide pictures and list for the questions page (ask/), so people can browse the slides on a phone
#   and see the slide they ask about.
#
# Opens the deck in a headless browser, shows every numbered slide at its last step, and writes into <repo>/ask/:
#   slides/sNN.jpg (960 x 540, the preview)   slides/tNN.jpg (480 x 270, the grid)   slides.json (number, deck position, part, title)
# NN is the slide number on screen (01 to 64); the QR slides, which have no number, are left out.
#
#   python -m http.server 8765        (from the folder above deck/, in another terminal)
#   python build_ask.py <repo folder> [url]
import io, json, os, sys
from playwright.sync_api import sync_playwright
from PIL import Image

REPO = sys.argv[1]
URL = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8765/deck/index.html"
OUT = os.path.join(REPO, "ask", "slides"); os.makedirs(OUT, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1600, "height": 900})
    pg.goto(URL)
    pg.wait_for_function("window.Reveal && Reveal.isReady && Reveal.isReady()", timeout=30000)
    pg.add_style_tag(content=".reveal .controls,.reveal .progress,.as-open{display:none!important}")
    pg.evaluate("document.fonts.ready")
    info = pg.evaluate("""() => [...document.querySelectorAll('.reveal .slides > section')].map((s, i) => {
        const h = s.querySelector('h1, h2'), eb = s.querySelector('.eyebrow'), m = eb && eb.textContent.match(/Part (\\d)/);
        const t = h ? [...h.childNodes].filter(n => !(n.classList && n.classList.contains('live'))).map(n => n.textContent).join('').replace(/\\s+/g, ' ').trim() : '';
        return { i, uncounted: s.dataset.visibility === 'uncounted', part: m ? +m[1] : null, title: t }; })""")
    slides, part, n = [], 0, 0
    for s in info:
        if s["uncounted"]:
            continue
        n += 1
        part = s["part"] if s["part"] is not None else (0 if n == 1 else part)
        i = s["i"]
        pg.evaluate(f"Reveal.slide({i}, 0, -1)"); pg.wait_for_timeout(500)
        last = pg.evaluate("(() => { const fr = [...Reveal.getCurrentSlide().querySelectorAll('.fragment')]; return fr.length ? Math.max(...fr.map(x => +x.dataset.fragmentIndex || 0)) : -1; })()")
        if last >= 0:
            pg.evaluate(f"Reveal.slide({i}, 0, {last})")
        pg.wait_for_timeout(1500)
        im = Image.open(io.BytesIO(pg.screenshot())).convert("RGB")
        im.resize((960, 540), Image.LANCZOS).save(os.path.join(OUT, f"s{n:02d}.jpg"), quality=72, optimize=True, progressive=True)
        im.resize((480, 270), Image.LANCZOS).save(os.path.join(OUT, f"t{n:02d}.jpg"), quality=66, optimize=True, progressive=True)
        slides.append({"n": n, "i": i, "part": part, "title": s["title"] or ("Cover" if n == 1 else f"Slide {n}")})
        print(f"{n:02d} {s['title'][:60]}", flush=True)
    b.close()

json.dump(slides, open(os.path.join(REPO, "ask", "slides.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("done:", len(slides), "slides in", OUT)
