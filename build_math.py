# build_math.py : typeset every equation of the deck in LaTeX style (Computer Modern), offline.
#
#   python build_math.py            (rewrites index.html in place; run it again after editing any data-tex)
#
# In index.html an equation is written once, as LaTeX, in a span:
#       <span class="tex" data-tex="\theta \sim p(\theta)"></span>
# This script fills each such span with an inline SVG drawn by matplotlib's mathtext engine with the
# Computer Modern fonts that ship with matplotlib, so the deck needs no TeX installation, no MathJax or
# KaTeX, and no network. Glyph outlines are stored once (the block between <!--texdefs--> markers) and
# reused by every equation. Sizes are in em, so an equation scales and colours with the text around it.
# Supported LaTeX is mathtext's subset: \frac \dfrac \sqrt \int \sum \prod \left \right \hat \mathrm
# \arg\min \underset \lceil \rceil \mid \propto \leq \geq \in \pm \cdot \ldots and Greek letters.
import io, os, re, html, sys
from collections import OrderedDict
from matplotlib.textpath import TextToPath
from matplotlib.font_manager import FontProperties
from matplotlib.path import Path

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, sys.argv[1] if len(sys.argv) > 1 else "index.html")
FS = 100.0                                    # one em = 100 SVG units
PROP = FontProperties(size=FS, math_fontfamily="cm")
T2P = TextToPath()
PAD = 3.0
GLYPHS = OrderedDict()                        # matplotlib glyph id -> (short id, path data)

def num(v):
    s = "%.1f" % v
    return s[:-2] if s.endswith(".0") else s

def path_d(verts, codes, flip=False):
    out, i, n = [], 0, len(codes)
    pt = (lambda p: f"{num(p[0])} {num(-p[1])}") if flip else (lambda p: f"{num(p[0])} {num(p[1])}")
    while i < n:
        c = codes[i]
        if c == Path.MOVETO: out.append("M" + pt(verts[i])); i += 1
        elif c == Path.LINETO: out.append("L" + pt(verts[i])); i += 1
        elif c == Path.CURVE3: out.append("Q" + pt(verts[i]) + " " + pt(verts[i + 1])); i += 2
        elif c == Path.CURVE4: out.append("C" + pt(verts[i]) + " " + pt(verts[i + 1]) + " " + pt(verts[i + 2])); i += 3
        elif c == Path.CLOSEPOLY: out.append("Z"); i += 1
        else: i += 1
    return "".join(out)

def tex_svg(tex):
    s = "$" + tex + "$"
    w, h, d = T2P.get_text_width_height_descent(s, PROP, ismath=True)
    info, gmap, rects = T2P.get_glyphs_mathtext(PROP, s)
    parts = []
    for gid, x, y, sc in info:
        if gid not in GLYPHS:
            verts, codes = gmap[gid]
            GLYPHS[gid] = (f"tg{len(GLYPHS)}", path_d(verts, codes))
        k = ("%.3f" % sc).rstrip("0").rstrip(".")
        parts.append(f'<use href="#{GLYPHS[gid][0]}" transform="translate({num(x)} {num(-y)}) scale({k} -{k})"/>')
    for verts, codes in rects:
        parts.append(f'<path d="{path_d(verts, codes, flip=True)}"/>')
    asc = h - d
    vb = f"{num(-PAD)} {num(-(asc + PAD))} {num(w + 2 * PAD)} {num(h + 2 * PAD)}"
    style = f"width:{(w + 2 * PAD) / FS:.3f}em;height:{(h + 2 * PAD) / FS:.3f}em;vertical-align:{-(d + PAD) / FS:.3f}em"
    label = html.escape(tex, quote=True)
    return f'<svg class="texsvg" viewBox="{vb}" style="{style}" role="img" aria-label="{label}">{"".join(parts)}</svg>'

doc = io.open(SRC, encoding="utf-8").read()
pat = re.compile(r'(<span class="tex[^"]*" data-tex="([^"]*)"[^>]*>)(.*?)(</span>)', re.S)
count, failed = 0, []
def fill(m):
    global count
    tex = html.unescape(m.group(2))
    try:
        svg = tex_svg(tex); count += 1
    except Exception as e:
        failed.append((tex, str(e).splitlines()[0][:120])); svg = f'<b style="color:red">TeX error</b>'
    return m.group(1) + svg + m.group(4)
doc = pat.sub(fill, doc)
defs = '<!--texdefs--><svg id="texdefs" width="0" height="0" style="position:absolute" aria-hidden="true"><defs>' + "".join(f'<path id="{i}" d="{d}"/>' for i, d in GLYPHS.values()) + "</defs></svg><!--/texdefs-->"
if "<!--texdefs-->" in doc:
    doc = re.sub(r"<!--texdefs-->.*?<!--/texdefs-->", lambda m: defs, doc, flags=re.S)
else:
    m = re.search(r"<body[^>]*>", doc); assert m, "no <body>"
    doc = doc[:m.end()] + "\n" + defs + doc[m.end():]
io.open(SRC, "w", encoding="utf-8", newline="\n").write(doc)
print(f"equations typeset: {count} | distinct glyphs: {len(GLYPHS)} | glyph block: {len(defs)} bytes | file: {len(doc.encode('utf-8'))} bytes")
for t, e in failed: print("FAILED:", t, "->", e)
if failed: sys.exit(1)
