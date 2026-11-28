"""Shared design tokens + SVG helpers (stdlib only)."""
from xml.sax.saxutils import escape as _esc
FONT = "'JetBrains Mono','SF Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
C = dict(bg="#080B12", navy="#0B1020", gold="#D6B45C", goldhi="#F1DFA6", golddk="#8E7B3C", silver="#C5CAD4", text="#E8ECF4",
         muted="#8995AC", dim="#5C6886", line="#1C2540", line2="#2A3558")
CW = 0.62   # assumed mono glyph advance (em) used for typing clips / chip widths
def esc(s): return _esc(str(s), {'"': "&quot;"})

def svg(w, h, body, title, desc="", defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t d" font-family="{FONT}">\n'
            f'<title id="t">{esc(title)}</title><desc id="d">{esc(desc or title)}</desc>\n<defs>{defs}</defs>\n{body}\n</svg>\n')

def panel(w, h, brackets=True, grid=True, vignette=True, rx=0):
    defs = (f'<radialGradient id="pbg" cx="50%" cy="45%" r="75%"><stop offset="0" stop-color="{C["navy"]}"/><stop offset="1" stop-color="{C["bg"]}"/></radialGradient>'
            f'<pattern id="pgrid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="{C["silver"]}" stroke-opacity=".05"/></pattern>'
            f'<linearGradient id="gold" x1="0" x2="1"><stop offset="0" stop-color="{C["goldhi"]}"/><stop offset="1" stop-color="{C["gold"]}"/></linearGradient>')
    b = f'<rect width="{w}" height="{h}" rx="{rx}" fill="url(#pbg)"/>'
    if grid: b += f'<rect width="{w}" height="{h}" rx="{rx}" fill="url(#pgrid)"/>'
    b += f'<rect x="6.5" y="6.5" width="{w-13}" height="{h-13}" rx="{rx}" fill="none" stroke="{C["line"]}"/>'
    if brackets:
        for x, y, sx, sy in ((6, 6, 1, 1), (w - 6, 6, -1, 1), (6, h - 6, 1, -1), (w - 6, h - 6, -1, -1)):
            b += f'<path d="M{x} {y+22*sy}V{y}H{x+22*sx}" fill="none" stroke="{C["gold"]}" stroke-opacity=".55" stroke-width="1.6"/>'
    return defs, b

def text(x, y, s, size=18, fill=None, weight=400, sp=0, anchor="start", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill or C["text"]}" font-weight="{weight}" letter-spacing="{sp}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'

def chip(x, y, label, size=13, pad=12, h=28, stroke=None, fill=None, color=None):
    w = int(len(label) * (size * CW + 1.2) + pad * 2)
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{fill or C["navy"]}" stroke="{stroke or C["line2"]}"/>'
            + text(x + pad, y + h / 2 + size * .36, label, size, color or C["silver"], sp=1.2)), w

def steps(n):    # evenly spaced discrete keyTimes (first 0, last 1)
    return ";".join(f"{k/(n-1):.5f}".rstrip("0").rstrip(".") if 0 < k < n - 1 else ("0" if k == 0 else "1") for k in range(n))
