"""Builds dark_mode.svg and light_mode.svg (neofetch-style profile card).
Run daily by .github/workflows/update-card.yml.
Env: GITHUB_TOKEN (or ACCESS_TOKEN) for stats, CARD_EMAIL for the email line."""
import datetime, html, json, os, time, urllib.request

USER = "Sanidhya-Jindal"
BIRTH = datetime.date(2005, 10, 8)
WIDTH = 60  # characters per info line

INFO = [
    ("OS", "Windows 11"),
    ("Uptime", None),  # filled in from BIRTH
    ("Host", "NIT Rourkela (B.Tech '27)"),
    ("Kernel", "ML / AI Engineer"),
    ("IDE", "VS Code, Jupyter"),
    None,
    ("Languages.Programming", "Python, Java, JavaScript, SQL"),
    ("Languages.Computer", "HTML, CSS, JSON, Markdown"),
    ("Languages.Real", "English, Hindi"),
    None,
    ("AI.Focus", "LLM Agents, RAG, Computer Vision"),
    ("AI.Stack", "PyTorch, LangChain, LangGraph, FastAPI"),
    ("AI.Infra", "FAISS, Qdrant, pgvector, Docker"),
    ("Hobbies.Sports", "Table Tennis, Cricket"),
]
CONTACT = [
    ("Email.Personal", os.environ.get("CARD_EMAIL", "")),
    ("LinkedIn", "sanidhya-jindal-08b3b9290"),
]

THEMES = {
    "dark_mode.svg": dict(bg="#161b22", text="#c9d1d9", key="#ffa657", value="#a5d6ff", cc="#616e7f", add="#3fb950", dele="#f85149"),
    "light_mode.svg": dict(bg="#f6f8fa", text="#24292f", key="#953800", value="#0a3069", cc="#c2cfde", add="#1a7f37", dele="#cf222e"),
}


def api(path):
    token = os.environ.get("ACCESS_TOKEN") or os.environ.get("GITHUB_TOKEN")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": USER}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    for _ in range(10):  # stats endpoints answer 202 while GitHub computes them
        with urllib.request.urlopen(urllib.request.Request("https://api.github.com" + path, headers=headers)) as r:
            body = r.read()
            if r.status == 202:
                time.sleep(5)
                continue
            return json.loads(body) if body else None
    return None


def contributions(created):
    """Total contributions since the account was created (same number as the contribution calendar)."""
    token = os.environ.get("ACCESS_TOKEN") or os.environ.get("GITHUB_TOKEN")
    start, now = datetime.datetime.fromisoformat(created.replace("Z", "+00:00")), datetime.datetime.now(datetime.timezone.utc)
    parts = []
    while start < now:
        end = min(start + datetime.timedelta(days=365), now)
        parts.append(f'y{len(parts)}: contributionsCollection(from: "{start.isoformat()}", to: "{end.isoformat()}") '
                     "{ contributionCalendar { totalContributions } }")
        start = end
    q = json.dumps({"query": f'{{ user(login: "{USER}") {{ {" ".join(parts)} }} }}'}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=q, headers={"Authorization": f"Bearer {token}", "User-Agent": USER})
    with urllib.request.urlopen(req) as r:
        data = json.load(r)["data"]["user"]
    return sum(v["contributionCalendar"]["totalContributions"] for v in data.values())


def github_stats():
    user = api(f"/users/{USER}")
    repos = api(f"/users/{USER}/repos?per_page=100&type=owner")
    own = [r for r in repos if not r["fork"]]
    add = dele = 0
    for r in own:
        for week, a, d in api(f"/repos/{USER}/{r['name']}/stats/code_frequency") or []:  # all commits in the repo
            add, dele = add + a, dele - d
    return dict(repos=user["public_repos"], stars=sum(r["stargazers_count"] for r in own),
                followers=user["followers"], contributions=contributions(user["created_at"]), add=add, dele=dele)


def uptime(today):
    y, m, d = today.year - BIRTH.year, today.month - BIRTH.month, today.day - BIRTH.day
    if d < 0:
        m -= 1
        d += (today.replace(day=1) - datetime.timedelta(days=1)).day
    if m < 0:
        y, m = y - 1, m + 12
    plural = lambda n, w: f"{n} {w}{'s' if n != 1 else ''}"
    return f"{plural(y, 'year')}, {plural(m, 'month')}, {plural(d, 'day')}"


def esc(s):
    return html.escape(s, quote=False)


def kv(key, value, width=WIDTH, prefix=". "):
    """'. key: ....... value' padded to width characters, as SVG tspans."""
    dots = "." * max(1, width - len(prefix) - len(key) - 2 - len(value) - 1)
    return (f'{prefix}<tspan class="key">{esc(key)}</tspan>:'
            f'<tspan class="cc"> {dots} </tspan><tspan class="value">{esc(value)}</tspan>')


def header(title):
    return f"{esc(title)} " + "—" * (WIDTH - len(title) - 1)


def build_lines(s, today):
    lines = [header("sanidhya@jindal")]
    for item in INFO:
        if item is None:
            lines.append(". ")
        else:
            k, v = item
            lines.append(kv(k, v if v else uptime(today)))
    lines += [". ", header("- Contact")]
    lines += [kv(k, v) for k, v in CONTACT if v]
    lines += [". ", header("- GitHub Stats")]
    half = 31
    lines.append(kv("Repos", f"{s['repos']}", half) + " | " + kv("Stars Earned", f"{s['stars']}", WIDTH - half - 3, ""))
    lines.append(kv("Contributions", f"{s['contributions']:,}", half) + " | " + kv("Followers", f"{s['followers']}", WIDTH - half - 3, ""))
    tail = f" ( {s['add']:,}++, {s['dele']:,}-- )"
    lines.append(kv("Lines of Code", f"{s['add'] - s['dele']:,}", WIDTH - len(tail))
                 + f' ( <tspan class="add">{s["add"]:,}++</tspan>, <tspan class="del">{s["dele"]:,}--</tspan> )')
    return lines


def svg(lines, art, t):
    h = max(len(lines), len(art)) * 20 + 30
    x = 15 + max(len(l) for l in art) * 9.2 + 25  # text column starts right after the art
    w = x + WIDTH * 9.2 + 15
    top = 30 + max(0, len(art) - len(lines)) // 2 * 20  # center info next to the art
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" font-family="ConsolasFallback,Consolas,\'DejaVu Sans Mono\',monospace" width="{w}px" height="{h}px" font-size="16px">',
           f'<style>.key{{fill:{t["key"]}}}.value{{fill:{t["value"]}}}.cc{{fill:{t["cc"]}}}.add{{fill:{t["add"]}}}.del{{fill:{t["dele"]}}}text,tspan{{white-space:pre}}</style>',
           f'<rect width="{w}px" height="{h}px" fill="{t["bg"]}" rx="15"/>',
           f'<text x="15" y="30" fill="{t["text"]}">']
    out += [f'<tspan x="15" y="{30 + i * 20}">{esc(l)}</tspan>' for i, l in enumerate(art)]
    out.append(f'</text>\n<text x="{x}" y="{top}" fill="{t["text"]}">')
    out += [f'<tspan x="{x}" y="{top + i * 20}">{l}</tspan>' for i, l in enumerate(lines)]
    out.append("</text>\n</svg>\n")
    return "\n".join(out)


def main(stats=None):
    here = os.path.dirname(os.path.abspath(__file__))
    art = open(os.path.join(here, "ascii.txt"), encoding="utf-8").read().rstrip("\n").split("\n")
    lines = build_lines(stats or github_stats(), datetime.date.today())
    for name, theme in THEMES.items():
        with open(os.path.join(here, name), "w", encoding="utf-8") as f:
            f.write(svg(lines, art, theme))


if __name__ == "__main__":
    main()
