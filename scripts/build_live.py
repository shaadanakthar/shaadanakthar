#!/usr/bin/env python3
"""
Live profile assets (stdlib only). Pulls REAL numbers from GitHub and renders:
  assets/generated/stats.svg    repos / stars / followers / contributions / languages
  assets/generated/terrain.svg  isometric activity terrain (1 block = 1 day)
  assets/generated/snake.svg    contribution snake (pure SVG/SMIL, no third-party action)
  assets/generated/data.json    the raw numbers used (auditable)
Source order: GitHub API (GITHUB_TOKEN) -> public HTML fallback. If nothing can be fetched, existing files are left untouched.
"""
import datetime as dt, json, math, os, re, sys, urllib.request
from common import *
USER = os.environ.get("GH_USER", "shaadanakthar"); TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.environ.get("OUT_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "generated")); os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "profile-readme-builder"}
def get(url, headers=None, data=None):
    h = dict(UA); h.update(headers or {})
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=30) as r: return r.read().decode("utf-8", "replace")
def api(path):
    h = {"Accept": "application/vnd.github+json"}
    if TOKEN: h["Authorization"] = f"Bearer {TOKEN}"
    return json.loads(get("https://api.github.com" + path, h))
def gql(q, v):
    return json.loads(get("https://api.github.com/graphql", {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}, json.dumps({"query": q, "variables": v}).encode()))

# ---------------------------------------------------------------- collection
def collect():
    d = {"user": USER, "updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"), "sources": {}}
    # 1) profile + repos + languages
    try:
        u = api(f"/users/{USER}"); repos = [r for r in api(f"/users/{USER}/repos?per_page=100&type=owner") if not r["fork"]]
        d.update(followers=u["followers"], repos=u["public_repos"], stars=sum(r["stargazers_count"] for r in repos))
        lang = {}
        for r in repos:
            for k, v in api(f"/repos/{USER}/{r['name']}/languages").items(): lang[k] = lang.get(k, 0) + v
        d.update(languages=sorted(lang.items(), key=lambda kv: -kv[1]), lang_mode="bytes", repo_names=[r["name"] for r in repos]); d["sources"]["profile"] = "GitHub REST API"
    except Exception as e:
        print("API unavailable (%s) -> HTML fallback" % e)
        prof = get(f"https://github.com/{USER}"); lst = get(f"https://github.com/{USER}?tab=repositories")
        d["followers"] = int(re.search(r'(\d[\d,]*)\s*</span>\s*followers', prof).group(1).replace(",", ""))
        d["repos"] = int(re.search(r'Repositories[^<]*<span[^>]*title="(\d+)"', prof).group(1))
        names = [(m.start(), m.group(1)) for m in re.finditer(r'href="/%s/([A-Za-z0-9_.-]+)" itemprop="name codeRepository"' % USER, lst)] or \
                [(m.start(), m.group(1)) for m in re.finditer(r'href="/%s/([A-Za-z0-9_.-]+)" itemprop' % USER, lst)]
        langs = [(m.start(), m.group(1)) for m in re.finditer(r'itemprop="programmingLanguage">([^<]+)<', lst)]
        cnt = {}
        for pos, l in langs:
            if any(p < pos for p, _ in names): cnt[l] = cnt.get(l, 0) + 1
        stars = 0
        for _, n in names:
            try: stars += int(re.search(r'"stargazerCount":(\d+)', get(f"https://github.com/{USER}/{n}")).group(1))
            except Exception: pass
        d.update(stars=stars, languages=sorted(cnt.items(), key=lambda kv: -kv[1]), lang_mode="primary", repo_names=[n for _, n in names]); d["sources"]["profile"] = "GitHub public pages (API unavailable)"
    # 2) contribution calendar
    days = []
    if TOKEN:
        try:
            q = "query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"
            cal = gql(q, {"l": USER})["data"]["user"]["contributionsCollection"]["contributionCalendar"]
            days = [(x["date"], x["contributionCount"]) for w in cal["weeks"] for x in w["contributionDays"]]; d["sources"]["calendar"] = "GitHub GraphQL API"
        except Exception as e: print("GraphQL failed:", e)
    if not days:
        h = get(f"https://github.com/users/{USER}/contributions")
        cells = re.findall(r'data-date="([\d-]+)" id="(contribution-day-component-\d+-\d+)"', h)
        tips = {m.group(1): m.group(2) for m in re.finditer(r'for="(contribution-day-component-\d+-\d+)"[^>]*>([^<]*)</tool-tip>', h)}
        for date, cid in cells:
            m = re.match(r"\s*(\d+)", tips.get(cid, "")); days.append((date, int(m.group(1)) if m else 0))
        d["sources"]["calendar"] = "GitHub public contribution graph"
    days.sort(); d["days"] = days; d["contributions"] = sum(c for _, c in days)
    return d

# ---------------------------------------------------------------- shared
RAMP = ["#7D6A2E", "#A88B3B", "#D6B45C", "#F1DFA6"]; EMPTY = "#121A2E"
def level(c): return 0 if c <= 0 else 1 if c < 3 else 2 if c < 6 else 3 if c < 10 else 4
def cell_color(c): return EMPTY if c <= 0 else RAMP[level(c) - 1]
def shade(hexc, k, base=(11, 16, 32)):
    r, g, b = (int(hexc[i:i + 2], 16) for i in (1, 3, 5)); return "#%02x%02x%02x" % tuple(int(base[j] + ([r, g, b][j] - base[j]) * k) for j in range(3))
def grid(days):
    first = dt.date.fromisoformat(days[0][0]); s0 = (first.weekday() + 1) % 7; start = first - dt.timedelta(days=s0)
    cells = {}
    for ds, c in days:
        dd = dt.date.fromisoformat(ds); cells[((dd - start).days // 7, (dd.weekday() + 1) % 7)] = (dd, c)
    return cells, max(k[0] for k in cells) + 1

# ---------------------------------------------------------------- stats.svg
def stats(d):
    w = 1200; langs = d["languages"]; tot = sum(v for _, v in langs) or 1; h = 372
    dd, b = panel(w, h); dd += f'<linearGradient id="gold2" x1="0" x2="1"><stop offset="0" stop-color="{C["goldhi"]}"/><stop offset="1" stop-color="{C["gold"]}"/></linearGradient>'
    mets = [("REPOSITORIES", d["repos"], "public"), ("STARS", d["stars"], "across public repos"), ("FOLLOWERS", d["followers"], "on GitHub"), ("CONTRIBUTIONS", d["contributions"], "last 12 months")]
    for i, (lab, val, sub) in enumerate(mets):
        x = 40 + i * 286
        b += f'<rect x="{x}" y="40" width="270" height="150" fill="{C["navy"]}" fill-opacity=".75" stroke="{C["line"]}"/><path d="M{x} 58V40H{x+18}" fill="none" stroke="{C["gold"]}" stroke-opacity=".7" stroke-width="1.5"/>'
        b += text(x + 24, 78, lab, 13, C["muted"], 700, 3) + text(x + 24, 144, f"{val:,}", 64, "url(#gold2)", 700) + text(x + 24, 172, sub, 13, C["dim"], 400, 1)
    mode = "BY BYTES ACROSS REPOSITORIES" if d["lang_mode"] == "bytes" else "BY PRIMARY LANGUAGE PER REPOSITORY"
    b += text(40, 236, "LANGUAGES", 13, C["muted"], 700, 3) + text(1160, 236, mode, 12, C["dim"], 400, 2, "end")
    cols = [C["gold"], C["silver"], C["muted"], C["dim"], "#3A4562", "#2A3350"]; x = 40; items = langs[:5]; other = sum(v for _, v in langs[5:])
    if other: items = items + [("Other", other)]
    for i, (n, v) in enumerate(items):
        ww = max(6, 1120 * v / tot); b += f'<rect x="{x:.1f}" y="250" width="{max(ww-3,3):.1f}" height="16" fill="{cols[i]}"/>'; x += ww
    for i, (n, v) in enumerate(items):
        lx = 40 + (i % 3) * 374; ly = 300 + (i // 3) * 28
        b += f'<rect x="{lx}" y="{ly-11}" width="12" height="12" fill="{cols[i]}"/>' + text(lx + 24, ly, f"{n}", 15, C["text"], 700) + text(lx + 24 + len(n) * 9.6 + 12, ly, f"{100*v/tot:.1f}%", 15, C["muted"])
    if not langs: b += text(40, 300, "No language data yet.", 15, C["muted"])
    b += text(40, h - 22, f"SOURCE · {d['sources'].get('profile','GitHub').upper()} · UPDATED {d['updated']} UTC", 11, C["dim"], 400, 1.6)
    alt = f"GitHub statistics for {d['user']}: {d['repos']} public repositories, {d['stars']} stars, {d['followers']} followers, {d['contributions']} contributions in the last 12 months. Languages: " + (", ".join(f"{n} {100*v/tot:.0f}%" for n, v in items) or "none yet") + "."
    return svg(w, h, b, "GitHub statistics", alt, dd)

# ---------------------------------------------------------------- terrain.svg
def terrain(d):
    cells, weeks = grid(d["days"]); S, BW, kx, ky = 17.4, 12.4, 7.0, 6.0; w = 1200
    mx = max((c for _, c in cells.values()), default=0)
    X0 = (w - (weeks * S + 6 * kx)) / 2; Y0 = 96 + min(160, 10 + 12 * mx if mx else 0) + 6 * ky + 14; h = int(Y0 + 62); dd, b = panel(w, h)
    b += text(62, 54, "ACTIVITY TERRAIN", 15, C["gold"], 700, 3.4) + f'<rect x="40" y="43" width="9" height="9" fill="{C["gold"]}"/>'
    b += text(40, 78, "LAST 53 WEEKS · ONE BLOCK = ONE DAY · HEIGHT = CONTRIBUTIONS", 12, C["dim"], 400, 1.6) + text(1160, 54, f"{d['contributions']:,} CONTRIBUTIONS · PEAK {mx}/DAY", 14, C["silver"], 400, 1.4, "end")
    months = {}
    for r in range(7):
        dep = 6 - r
        for i in range(weeks):
            if (i, r) not in cells: continue
            date, c = cells[(i, r)]; x = X0 + i * S + dep * kx; yb = Y0 - dep * ky; hg = 0 if c <= 0 else min(160, 10 + 12 * c); yt = yb - hg
            top = cell_color(c); dx, dy = kx * .8, ky * .8
            if c > 0:
                b += f'<polygon points="{x:.1f},{yt:.1f} {x+BW:.1f},{yt:.1f} {x+BW:.1f},{yb:.1f} {x:.1f},{yb:.1f}" fill="{shade(top,.62)}"/>'
                b += f'<polygon points="{x+BW:.1f},{yt:.1f} {x+BW+dx:.1f},{yt-dy:.1f} {x+BW+dx:.1f},{yb-dy:.1f} {x+BW:.1f},{yb:.1f}" fill="{shade(top,.38)}"/>'
            b += f'<polygon points="{x:.1f},{yt:.1f} {x+BW:.1f},{yt:.1f} {x+BW+dx:.1f},{yt-dy:.1f} {x+dx:.1f},{yt-dy:.1f}" fill="{top}" stroke="{C["line2"] if c<=0 else shade(top,1.0)}" stroke-width=".6" stroke-opacity=".9"/>'
            if r == 6 and date.day <= 7: months[i] = date.strftime("%b").upper()
    for i, m in months.items(): b += text(X0 + i * S, Y0 + 34, m, 11, C["dim"], 400, 1.5)
    dd += f'<clipPath id="tc"><rect x="20" y="90" width="{w-40}" height="{h-110}"/></clipPath><linearGradient id="scan" x1="0" x2="1"><stop offset="0" stop-color="{C["gold"]}" stop-opacity="0"/><stop offset=".5" stop-color="{C["goldhi"]}" stop-opacity=".16"/><stop offset="1" stop-color="{C["gold"]}" stop-opacity="0"/></linearGradient>'
    b += f'<g clip-path="url(#tc)"><rect x="-140" y="90" width="140" height="{h-110}" fill="url(#scan)"><animateTransform attributeName="transform" type="translate" from="0 0" to="{w+140} 0" dur="9s" repeatCount="indefinite"/></rect></g>'
    return svg(w, h, b, "GitHub activity terrain", f"Isometric terrain of GitHub activity over the last 53 weeks for {d['user']}: {d['contributions']} contributions in total, busiest day {mx}. One block per day, block height proportional to contributions.", dd)

# ---------------------------------------------------------------- snake.svg
def snake(d):
    cells, weeks = grid(d["days"]); P, CS = 22, 18; w, h = 1200, 236; X0 = (w - weeks * P) / 2; Y0 = 62; L = 6; dt_ = .085
    path = []
    for col in range(weeks):
        rows = range(7) if col % 2 == 0 else range(6, -1, -1)
        for r in rows: path.append((col, r))
    pre = [(-(L - j), 0) for j in range(L)]; post = [(weeks + j, path[-1][1]) for j in range(L + 4)]
    ext = pre + path + post; M = len(ext) + L; T = M * dt_
    pos = lambda c, r: (round(X0 + c * P, 1), Y0 + r * P)
    dd, b = panel(w, h); b += text(62, 36, "LIVING CONTRIBUTION SYSTEM", 14, C["gold"], 700, 3.4) + f'<rect x="40" y="26" width="9" height="9" fill="{C["gold"]}"/>' + text(1160, 36, f"{d['contributions']:,} CONTRIBUTIONS · LAST 12 MONTHS", 12, C["dim"], 400, 1.6, "end")
    for k, (col, r) in enumerate(path):
        c = cells.get((col, r), (None, 0))[1]; x, y = pos(col, r); s = len(pre) + k
        if c > 0:
            b += f'<rect x="{x}" y="{y}" width="{CS}" height="{CS}" rx="3" fill="{cell_color(c)}"><animate attributeName="fill" calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite" values="{cell_color(c)};{EMPTY};{EMPTY}" keyTimes="0;{s/M:.5f};1"/></rect>'
        else: b += f'<rect x="{x}" y="{y}" width="{CS}" height="{CS}" rx="3" fill="{EMPTY}"/>'
    cols = [C["goldhi"], "#E3CB85", "#CDAE5C", "#AE9048", "#8E7B3C", "#6B5B2C"]
    for k in range(L - 1, -1, -1):
        vals = ";".join("%s,%s" % pos(*ext[min(max(t - k, 0), len(ext) - 1)]) for t in range(M)) + ";" + "%s,%s" % pos(*ext[-1]); kt = steps(M + 1)
        sz = CS - k * .6
        b += f'<rect width="{sz:.1f}" height="{sz:.1f}" rx="4" fill="{cols[k]}"><animateTransform attributeName="transform" type="translate" calcMode="discrete" dur="{T:.2f}s" repeatCount="indefinite" values="{vals}" keyTimes="{kt}"/></rect>'
    return svg(w, h, b, "Contribution snake", f"Animated snake travelling the GitHub contribution graph for {d['user']} ({d['contributions']} contributions in the last 12 months).", dd)

if __name__ == "__main__":
    try: data = collect()
    except Exception as e:
        print("Could not collect real data -> leaving existing assets untouched:", e); sys.exit(0)
    json.dump(data, open(os.path.join(OUT, "data.json"), "w"), indent=1)
    for name, fn in (("stats.svg", stats), ("terrain.svg", terrain), ("snake.svg", snake)):
        open(os.path.join(OUT, name), "w", encoding="utf-8").write(fn(data)); print("wrote", name)
    print({k: data[k] for k in ("repos", "stars", "followers", "contributions", "languages", "lang_mode")})
