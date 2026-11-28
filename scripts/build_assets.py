#!/usr/bin/env python3
"""Static SVG assets: typing strip, terminal, project panels, section headers, contact chips, footer."""
import math, os
from common import *
OUT = os.environ.get("OUT_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")); os.makedirs(OUT, exist_ok=True)
def save(name, s): open(os.path.join(OUT, name), "w", encoding="utf-8").write(s); print("wrote", name, len(s) // 1024 or 1, "KB")

# ------------------------------------------------------------------ contact chips (fixed pixel size in README)
def contact(name, label):
    w, h = 180, 48; d, b = panel(w, h, brackets=False, grid=False, rx=3)
    b += f'<rect x="14" y="19" width="10" height="10" fill="{C["gold"]}"/>' + text(36, 30, label, 15, C["goldhi"], 700, 2.2)
    save(f"chip-{name}.svg", svg(w, h, b, f"{label} link", f"Link to {label}", d))
for n, l in (("github", "GITHUB"), ("linkedin", "LINKEDIN"), ("instagram", "INSTAGRAM"), ("email", "EMAIL")): contact(n, l)

# ------------------------------------------------------------------ section headers
def header(idx, label, fname, right):
    w, h = 1200, 60; d, b = panel(w, h, brackets=False, grid=True)
    lx = 40 + len(idx) * 16
    b += text(40, 37, idx, 18, C["gold"], 700, 2) + text(lx + 6, 37, "/", 18, C["dim"]) + text(lx + 30, 37, label, 18, C["text"], 700, 5)
    x0 = lx + 30 + len(label) * 16.5 + 24
    b += f'<line x1="{x0}" y1="30" x2="{w-190}" y2="30" stroke="{C["line2"]}"/>'
    for k in range(int(x0), w - 190, 24): b += f'<line x1="{k}" y1="{26 if (k-int(x0))%96 else 22}" x2="{k}" y2="30" stroke="{C["line2"]}"/>'
    b += text(w - 40, 35, right, 12, C["dim"], 400, 2.4, "end")
    save(fname, svg(w, h, b, f"{idx} / {label}", f"Section header: {label}", d))
header("01", "PROFILE", "section-profile.svg", "IDENTITY.TXT")
header("02", "TERMINAL", "section-terminal.svg", "SKILLS · FOCUS")
header("03", "FLAGSHIP", "section-flagship.svg", "PROJECT 01")
header("04", "SELECTED WORK", "section-work.svg", "PROJECTS 02–06")
header("05", "LIVE TELEMETRY", "section-telemetry.svg", "AUTO-UPDATED · GITHUB ACTIONS")

# ------------------------------------------------------------------ typing strip (loops)
PHRASES = ["AI/ML student exploring applied machine learning", "Building full-stack apps with React, Node.js and MongoDB",
           "Experimenting with Generative AI and the Gemini API", "Securing AI browser agents against prompt injection"]
def typing():
    w, h, fs, TPC, T = 1200, 68, 24, .045, 5.4; C_ = T * len(PHRASES); d, b = panel(w, h, brackets=False, grid=False)
    b += f'<line x1="40" y1="{h-14}" x2="{w-40}" y2="{h-14}" stroke="{C["line"]}"/>' + text(40, 42, "›", fs, C["gold"], 700)
    cwid = fs * CW; x0 = 76
    for i, ph in enumerate(PHRASES):
        n = len(ph); a = i * T; bt = a + n * TPC; c = a + T - .45
        tm, vl = [0.0], [0.0]
        for k in range(1, n + 1): tm.append((a + (bt - a) * k / n) / C_); vl.append(round(cwid * k, 1))
        tm += [c / C_, 1.0]; vl += [0.0, 0.0]
        # keep first keyTime at 0 and make start-of-phrase hold at 0
        tm.insert(1, a / C_) if a > 0 else None; vl.insert(1, 0.0) if a > 0 else None
        kt = ";".join(f"{x:.5f}" for x in tm); vv = ";".join(str(x) for x in vl)
        d += f'<clipPath id="c{i}"><rect x="{x0}" y="10" width="0" height="46" data-w="{cwid*n:.0f}"><animate attributeName="width" calcMode="discrete" dur="{C_}s" repeatCount="indefinite" values="{vv}" keyTimes="{kt}"/></rect></clipPath>'
        b += f'<g clip-path="url(#c{i})">' + text(x0, 42, ph, fs, C["text"]) + "</g>"
        cx = ";".join(str(round(x0 + v, 1)) for v in vl)
        b += (f'<g opacity="0"><animate attributeName="opacity" calcMode="discrete" dur="{C_}s" repeatCount="indefinite" values="0;1;0;0" keyTimes="0;{max(a/C_,1e-4):.5f};{c/C_:.5f};1" />'
              f'<rect y="18" width="11" height="28" fill="{C["gold"]}" x="{x0}"><animate attributeName="x" calcMode="discrete" dur="{C_}s" repeatCount="indefinite" values="{cx}" keyTimes="{kt}"/>'
              f'<animate attributeName="fill-opacity" dur="1s" repeatCount="indefinite" values="1;1;.15;.15;1" keyTimes="0;.5;.5;.9;1" calcMode="discrete"/></rect></g>')
    b += text(w - 40, 42, "LIVE", 12, C["dim"], 400, 3, "end") + f'<circle cx="{w-92}" cy="37" r="3.5" fill="{C["gold"]}"><animate attributeName="opacity" values="1;.25;1" dur="2.4s" repeatCount="indefinite"/></circle>'
    save("typing.svg", svg(w, h, b, "Typing animation of current focus areas", "Animated text cycling through: " + "; ".join(PHRASES), d))
typing()

# ------------------------------------------------------------------ developer terminal (plays once)
def terminal():
    fs, lh, x0, y0, w = 20, 31, 56, 112, 1200
    L = [("cmd", "whoami"), ("out", [("shaadan akthar · ai/ml student · full-stack developer", C["silver"], 0)]),
         ("cmd", "cat focus.md"),
         ("out", [("→ ", C["gold"], 0), ("applied AI & machine learning · generative AI (Gemini API)", C["silver"], 26)]),
         ("out", [("→ ", C["gold"], 0), ("full-stack web · React · Node.js · Express · MongoDB · REST", C["silver"], 26)]),
         ("out", [("→ ", C["gold"], 0), ("secure AI agents · defence against prompt injection", C["silver"], 26)]),
         ("cmd", "ls ~/skills"),
         ("out", [("languages", C["gold"], 0), ("python  java  c  javascript  html  css", C["silver"], 150)]),
         ("out", [("web", C["gold"], 0), ("react  node.js  express  mongodb  rest-apis", C["silver"], 150)]),
         ("out", [("ai", C["gold"], 0), ("machine-learning  generative-ai  gemini-api  opencv", C["silver"], 150)]),
         ("out", [("tools", C["gold"], 0), ("git  github", C["silver"], 150)]),
         ("cmd", "echo $ALSO_USED"),
         ("out", [("c++ · c# · flask · tensorflow · numpy · next.js · tailwind", C["muted"], 0)]),
         ("out", [("mysql · oracle · vercel · netlify", C["muted"], 0)]),
         ("cmd", "status --now"),
         ("fin", "3rd-year B.E. AI/ML @ AJIET · open to collaborating")]
    h = y0 + len(L) * lh + 44; d, b = panel(w, h, brackets=True)
    b += f'<rect x="7" y="7" width="{w-14}" height="48" fill="{C["bg"]}" fill-opacity=".7"/><line x1="7" y1="55" x2="{w-7}" y2="55" stroke="{C["line"]}"/>'
    for i, c_ in enumerate((C["gold"], C["silver"], C["dim"])): b += f'<circle cx="{34+i*22}" cy="31" r="5" fill="{c_}" fill-opacity=".85"/>'
    b += text(w // 2, 37, "shaadan@identity: ~", 15, C["muted"], 400, 1.5, "middle") + text(w - 36, 37, "zsh · 80×24", 12, C["dim"], 400, 1.5, "end")
    t = .6; y = y0
    for kind, v in L:
        if kind == "cmd":
            n = len(v) + 2; dur = max(.5, n * .035); vals = ";".join(str(round(fs * CW * k, 1)) for k in range(n + 1)); kt = steps(n + 1)
            d += f'<clipPath id="k{int(y)}"><rect x="{x0}" y="{y-fs}" width="0" height="{lh}" data-w="{fs*CW*n+4:.0f}"><animate attributeName="width" calcMode="discrete" begin="{t:.2f}s" dur="{dur:.2f}s" fill="freeze" values="{vals}" keyTimes="{kt}"/></rect></clipPath>'
            b += f'<g clip-path="url(#k{int(y)})">' + text(x0, y, "$", fs, C["gold"], 700) + text(x0 + fs * CW * 2, y, v, fs, C["text"]) + "</g>"
            t += dur + .25
        elif kind == "fin":
            b += f'<g opacity="0"><set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/>' + text(x0, y, v, fs, C["goldhi"], 700)
            b += f'<rect x="{x0+fs*CW*(len(v)+1)}" y="{y-fs+3}" width="11" height="{fs+3}" fill="{C["gold"]}"><animate attributeName="fill-opacity" dur="1.1s" repeatCount="indefinite" values="1;1;0;0;1" keyTimes="0;.5;.5;.95;1" calcMode="discrete"/></rect></g>'
        else:
            b += f'<g opacity="0"><set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/>' + "".join(text(x0 + dx, y, s_, fs, col, 700 if col == C["gold"] and dx == 0 and len(s_) > 2 else 400) for s_, col, dx in v) + "</g>"
            t += .16
        y += lh
    save("terminal.svg", svg(w, h, b, "Developer terminal", "Terminal listing: whoami, current focus, skills (Python, Java, C, JavaScript, HTML, CSS, React, Node.js, Express, MongoDB, REST APIs, ML, Generative AI, Gemini API, OpenCV, Git, GitHub), other tools used, and status.", d))
terminal()

# ------------------------------------------------------------------ project panels
def chips_row(x, y, labels, **kw):
    s = ""; 
    for l in labels: c, w = chip(x, y, l, **kw); s += c; x += w + 10
    return s
def flood():
    w, h = 1200, 626; d, b = panel(w, h)
    d += f'<marker id="ar" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 1L9 5L0 9z" fill="{C["gold"]}"/></marker><marker id="ar2" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 1L9 5L0 9z" fill="{C["dim"]}"/></marker>'
    b += text(78, 62, "FLAGSHIP PROJECT", 15, C["gold"], 700, 3.4) + f'<rect x="56" y="51" width="9" height="9" fill="{C["gold"]}"/>'
    s, sw = chip(1144 - 330, 36, "LOCAL REPLAY DEMO · SYNTHETIC DATA", 12, 12, 30, color=C["muted"]); b += s
    b += text(56, 134, "FLOODSHIELD OPS", 58, "url(#gold)", 700, 1.5)
    b += text(56, 176, "AI-assisted pre-flood operations dashboard for a city control room.", 21, C["silver"])
    b += text(56, 214, "Operators replay a flood scenario, review hotspots and critical facilities,", 18, C["muted"]) + text(56, 240, "compare baseline vs planned reachability, then approve a verified plan.", 18, C["muted"])
    nodes = [("SENSE", "replay data"), ("ASSESS", "hotspots"), ("PLAN", "proposes"), ("VERIFY", "simulator"), ("APPROVE", "human gate"), ("SANDBOX", "execution"), ("AUDIT", "record")]
    nw, nh, y = 128, 58, 330; gap = (1088 - nw * 7) / 6; xs = [56 + i * (nw + gap) for i in range(7)]; gate = {3, 4}
    for i, (n, sub) in enumerate(nodes):
        g = i in gate
        b += f'<rect x="{xs[i]:.1f}" y="{y}" width="{nw}" height="{nh}" rx="3" fill="{C["navy"]}" stroke="{C["gold"] if g else C["line2"]}" stroke-width="{1.6 if g else 1}"/>'
        b += text(xs[i] + nw / 2, y + 36, n, 17, C["goldhi"] if g else C["text"], 700, 2, "middle") + text(xs[i] + nw / 2, y + nh + 24, sub, 13, C["dim"], 400, 1, "middle")
        if i < 6: b += f'<line x1="{xs[i]+nw+3:.1f}" y1="{y+nh/2}" x2="{xs[i+1]-4:.1f}" y2="{y+nh/2}" stroke="{C["dim"]}" marker-end="url(#ar2)"/>'
    pv, pp = xs[3] + nw / 2, xs[2] + nw / 2
    b += f'<path d="M{pv} {y-2} C{pv} {y-48} {pp} {y-48} {pp} {y-4}" fill="none" stroke="{C["gold"]}" stroke-dasharray="5 5" marker-end="url(#ar)"/>' + text((pv + pp) / 2, y - 40, "REPLAN IF NEEDED", 12, C["gold"], 400, 2.4, "middle")
    d += f'<path id="flow" d="M{xs[0]+8:.1f} {y+nh/2} H{xs[6]+nw-8:.1f}"/>'
    b += f'<circle r="4.5" fill="{C["goldhi"]}"><animateMotion dur="7s" repeatCount="indefinite"><mpath href="#flow"/></animateMotion></circle>'
    b += f'<rect x="56" y="440" width="1088" height="94" fill="{C["navy"]}" stroke="{C["line"]}"/><rect x="56" y="440" width="4" height="94" fill="{C["gold"]}"/>'
    b += text(82, 466, "CORE SAFETY RULE", 13, C["gold"], 700, 3) + text(82, 497, "The planner proposes. A deterministic simulator verifies.", 20, C["text"]) + text(82, 523, "A human approves. Only then does sandbox execution run.", 20, C["text"])
    b += chips_row(56, 562, ["REACT + VITE", "EXPRESS ORCHESTRATOR", "DETERMINISTIC SIMULATOR", "SANDBOX-ONLY"], size=12, h=28)
    b += text(1144, 581, "shaadanakthar/FloodShieldops  ↗", 14, C["gold"], 700, 1, "end")
    save("project-floodshield.svg", svg(w, h, b, "FloodShield Ops — flagship project", "AI-assisted pre-flood operations dashboard. Pipeline: Sense, Assess, Plan, Verify with a deterministic simulator (replan if needed), human Approval, Sandbox execution, Audit. Core rule: the planner proposes, the simulator verifies, a human approves. Local replay demo with synthetic data. Built with React + Vite and an Express orchestrator.", d))
flood()

def card(fname, idx, tag, title, sub, lines, tags, repo, art, alt):
    w, h = 1200, 284; d, b = panel(w, h); d2 = ""
    b += text(56, 54, f"{idx}", 15, C["gold"], 700, 3) + text(92, 54, tag, 13, C["dim"], 400, 3.2)
    b += text(56, 106, title, 40, "url(#gold)", 700, 1.5) + text(56, 140, sub, 19, C["silver"])
    for i, l in enumerate(lines): b += text(56, 174 + i * 25, l, 16, C["muted"])
    b += chips_row(56, 222, tags, size=12, h=28)
    b += text(1144, 252, repo + "  ↗", 14, C["gold"], 700, 1, "end")
    ad, ab = art(); d += ad
    save(fname, svg(w, h, b + ab, alt.split(" — ")[0], alt, d))
def art_gadget():
    x0, y = 716, 78; bx = [("REACT UI", "vite · tailwind"), ("EXPRESS API", "rest · auth"), ("MONGODB", "products · carts")]
    s = ""; d = f'<path id="g1" d="M{x0+60} {y+110} H{x0+60+2*142}"/>'
    for i, (n, sub) in enumerate(bx):
        xx = x0 + i * 142; s += f'<rect x="{xx}" y="{y+82}" width="120" height="56" rx="3" fill="{C["navy"]}" stroke="{C["gold"] if i == 1 else C["line2"]}"/>' + text(xx + 60, y + 108, n, 13, C["text"], 700, 1.2, "middle") + text(xx + 60, y + 126, sub, 10, C["dim"], 400, .5, "middle")
        if i < 2: s += f'<line x1="{xx+122}" y1="{y+110}" x2="{xx+140}" y2="{y+110}" stroke="{C["dim"]}"/>'
    s += f'<circle r="4" fill="{C["goldhi"]}"><animateMotion dur="3.6s" repeatCount="indefinite"><mpath href="#g1"/></animateMotion></circle>'
    s += text(x0, y + 54, "FULL-STACK TOPOLOGY", 12, C["dim"], 400, 3)
    return d, s
def art_portfolio():
    cx, cy = 950, 128; d = ""; s = text(760, 132 - 56, "ORBITAL SCENE", 12, C["dim"], 400, 3)
    for i, ang in enumerate((0, 60, 120)):
        s += f'<ellipse cx="{cx}" cy="{cy}" rx="104" ry="34" transform="rotate({ang} {cx} {cy})" fill="none" stroke="{C["silver"]}" stroke-opacity=".35"/>'
    s += f'<circle cx="{cx}" cy="{cy}" r="30" fill="none" stroke="{C["gold"]}" stroke-opacity=".9"/><circle cx="{cx}" cy="{cy}" r="5" fill="{C["goldhi"]}"/>'
    s += f'<ellipse cx="{cx}" cy="{cy}" rx="30" ry="9" fill="none" stroke="{C["gold"]}" stroke-opacity=".5"/><ellipse cx="{cx}" cy="{cy}" rx="9" ry="30" fill="none" stroke="{C["gold"]}" stroke-opacity=".5"/>'
    for i, (ang, dur) in enumerate(((0, 6), (60, 9), (120, 12))):
        d += f'<path id="o{i}" d="M{cx-104} {cy} a104 34 0 1 0 208 0 a104 34 0 1 0 -208 0" transform="rotate({ang} {cx} {cy})"/>'
        s += f'<circle r="4" fill="{C["goldhi"]}"><animateMotion dur="{dur}s" repeatCount="indefinite"><mpath href="#o{i}"/></animateMotion></circle>'
    return d, s
card("project-gadgethub.svg", "02", "FULL-STACK · E-COMMERCE", "GADGETHUB", "Electronics e-commerce platform", ["Product browsing, user authentication, shopping cart", "and an admin dashboard with image uploads."],
     ["REACT", "TAILWIND", "NODE.JS", "EXPRESS", "MONGODB", "REST API"], "shaadanakthar/GadgetHub", art_gadget,
     "GadgetHub — full-stack electronics e-commerce platform with product browsing, authentication, cart and admin dashboard. React, Tailwind, Node.js, Express, MongoDB.")
card("project-portfolio.svg", "03", "3D WEB · INTERACTIVE", "3D PORTFOLIO", "Interactive developer portfolio in Three.js", ["React Three Fiber scenes, floating 3D tech logos", "and GSAP scroll animation."],
     ["THREE.JS", "REACT THREE FIBER", "GSAP", "TAILWIND"], "shaadanakthar/portfolio", art_portfolio,
     "3D Portfolio — interactive 3D developer portfolio built with Three.js, React Three Fiber, GSAP and Tailwind.")

def more():
    items = [("04", "BOUNDARYGUARD", "AI SECURITY · AGENTS", ["Security layer for AI browser agents,", "defending against indirect prompt injection."]),
             ("05", "CODE MENTOR AI", "GENERATIVE AI · GEMINI API", ["AI-powered coding assistance built with", "generative AI and the Gemini API."]),
             ("06", "AI ATTENDANCE SYSTEM", "COMPUTER VISION · OPENCV", ["Computer-vision attendance system", "built with OpenCV and InsightFace."]),
             ("07", "PERFORMAI", "MACHINE LEARNING · SCIKIT-LEARN", ["Machine-learning project for", "predicting student performance."])]
    w, h = 1200, 372; d, b = panel(w, h)
    for i, (n, t_, tag, ls) in enumerate(items):
        x = 40 + (i % 2) * 566; y = 40 + (i // 2) * 160
        b += f'<rect x="{x}" y="{y}" width="548" height="140" fill="{C["navy"]}" fill-opacity=".7" stroke="{C["line"]}"/><path d="M{x} {y+18}V{y}H{x+18}" fill="none" stroke="{C["gold"]}" stroke-opacity=".7" stroke-width="1.5"/>'
        b += text(x + 24, y + 36, n, 13, C["gold"], 700, 3) + text(x + 60, y + 36, tag, 12, C["dim"], 400, 2.2) + text(x + 24, y + 70, t_, 24, C["goldhi"], 700, 1.2)
        b += text(x + 24, y + 100, ls[0], 15, C["muted"]) + text(x + 24, y + 122, ls[1], 15, C["muted"])
    save("projects-more.svg", svg(w, h, b, "More projects", "BoundaryGuard: security layer for AI browser agents against indirect prompt injection. Code Mentor AI: AI-powered coding assistance with Gemini API. AI Attendance System: computer vision with OpenCV and InsightFace. PerformAI: machine learning for student performance.", d))
more()

# ------------------------------------------------------------------ footer
def footer():
    w, h = 1200, 120; d, b = panel(w, h, brackets=False, grid=True)
    b += f'<ellipse cx="600" cy="60" rx="520" ry="26" fill="none" stroke="{C["line2"]}"/><ellipse cx="600" cy="60" rx="340" ry="16" fill="none" stroke="{C["gold"]}" stroke-opacity=".35"/>'
    d += f'<path id="orb" d="M80 60 a520 26 0 1 0 1040 0 a520 26 0 1 0 -1040 0"/>'
    b += f'<circle r="4" fill="{C["goldhi"]}"><animateMotion dur="14s" repeatCount="indefinite"><mpath href="#orb"/></animateMotion></circle>'
    b += f'<rect x="420" y="38" width="360" height="44" fill="{C["bg"]}"/>' + text(600, 57, "END OF TRANSMISSION", 14, C["muted"], 400, 6, "middle") + text(600, 76, "© SHAADAN AKTHAR · @shaadanakthar", 12, C["gold"], 700, 2, "middle")
    save("footer.svg", svg(w, h, b, "End of transmission — Shaadan Akthar", "Footer with an orbital line and the signature @shaadanakthar", d))
footer()
