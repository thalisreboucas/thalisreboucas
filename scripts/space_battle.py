"""Gera profile/space.svg: uma nave que destrói o gráfico de contribuições.

Uso:  GITHUB_TOKEN=... python scripts/space_battle.py <usuario> <saida.svg>
      python scripts/space_battle.py --demo <saida.svg>   (dados fictícios)
"""
import json, os, random, sys, urllib.request

CELL, GAP = 11, 3
STEP = CELL + GAP
LEFT, TOP = 24, 40
LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
         "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
COLORS = ["#161616", "#3a3a3a", "#6e6e6e", "#a8a8a8", "#ffffff"]
COL_TIME = 0.28          # segundos por coluna
BACK = 3.0               # tempo de volta da nave + regeneração


def gql(query, variables, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))["data"]


def fetch(user, token):
    """Soma todas as contribuições desde a criação da conta, por semana/dia do ano."""
    import datetime as dt
    created = gql("query($u:String!){user(login:$u){createdAt}}", {"u": user}, token)["user"]["createdAt"]
    first, last = int(created[:4]), dt.date.today().year
    q = """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){
      contributionsCollection(from:$f,to:$t){contributionCalendar{
      weeks{contributionDays{contributionCount}}}}}}"""
    total = [[0] * 7 for _ in range(53)]
    for y in range(first, last + 1):
        d = gql(q, {"u": user, "f": f"{y}-01-01T00:00:00Z", "t": f"{y}-12-31T23:59:59Z"}, token)
        weeks = d["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        for wi, w in enumerate(weeks[:53]):
            days = w["contributionDays"]
            offset = 7 - len(days) if wi == 0 else 0   # 1ª semana pode começar no meio
            for di, day in enumerate(days):
                total[wi][di + offset] += day["contributionCount"]
    vals = sorted(v for w in total for v in w if v)
    if not vals:
        return [[0] * 7 for _ in range(53)], (first, last)
    q1, q2, q3 = (vals[int(len(vals) * k)] for k in (.25, .5, .75))
    lv = lambda v: 0 if v == 0 else 1 if v <= q1 else 2 if v <= q2 else 3 if v <= q3 else 4
    return [[lv(v) for v in w] for w in total], (first, last)


def demo():
    random.seed(4)
    return [[random.choice([0, 0, 0, 1, 1, 2, 3, 4]) for _ in range(7)] for _ in range(53)]


def build(weeks, years=None):
    ncol = len(weeks)
    sweep = COL_TIME * ncol
    T = sweep + BACK
    W = LEFT * 2 + ncol * STEP - GAP
    grid_bottom = TOP + 7 * STEP - GAP
    ship_y = grid_bottom + 34
    H = ship_y + 30
    pct = lambda s: f"{s / T * 100:.3f}%"

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
           "<style>",
           f".c{{animation:hit {T:.2f}s linear infinite}}",
           f"@keyframes hit{{0%{{opacity:1;fill:#fff}}1.2%{{opacity:0}}"
           f"{pct(sweep + 0.6)}{{opacity:0}}{pct(sweep + 2.4)}{{opacity:1}}100%{{opacity:1}}}}",
           f".l{{opacity:0;animation:laser {T:.2f}s linear infinite}}",
           f"@keyframes laser{{0%{{opacity:1}}{pct(COL_TIME * 0.6)}{{opacity:0}}100%{{opacity:0}}}}",
           f".s{{animation:tw 3s ease-in-out infinite}}",
           "@keyframes tw{0%,100%{opacity:.15}50%{opacity:.8}}",
           f"#ship{{animation:fly {T:.2f}s linear infinite}}",
           f"@keyframes fly{{0%{{transform:translateX({LEFT + CELL / 2}px)}}"
           f"{pct(sweep)}{{transform:translateX({LEFT + (ncol - 1) * STEP + CELL / 2}px)}}"
           f"100%{{transform:translateX({LEFT + CELL / 2}px)}}}}",
           "#flame{animation:fl .15s steps(2) infinite}@keyframes fl{50%{opacity:.3}}",
           "</style>",
           f'<rect width="{W}" height="{H}" fill="#000"/>']

    rnd = random.Random(7)
    for _ in range(70):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        out.append(f'<circle class="s" cx="{x:.1f}" cy="{y:.1f}" r="{rnd.choice([.5, .7, 1])}" '
                   f'fill="#fff" style="animation-delay:-{rnd.uniform(0, 3):.2f}s"/>')

    label = f"TODAS AS CONTRIBUIÇÕES · {years[0]}–{years[1]}" if years else "CONTRIBUIÇÕES"
    out.append(f'<text x="{LEFT}" y="22" fill="#666" font-family="Montserrat,Segoe UI,Arial,sans-serif" '
               f'font-size="11" letter-spacing="2">{label}</text>')

    for c, week in enumerate(weeks):
        x = LEFT + c * STEP
        delay = f"animation-delay:{c * COL_TIME:.2f}s"
        tops = []
        for r, lv in enumerate(week):
            y = TOP + r * STEP
            out.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{COLORS[0]}"/>')
            if lv:
                tops.append(y)
                out.append(f'<rect class="c" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" '
                           f'fill="{COLORS[lv]}" style="{delay}"/>')
        if tops:
            lx = x + CELL / 2
            out.append(f'<line class="l" x1="{lx}" y1="{ship_y - 10}" x2="{lx}" y2="{min(tops)}" '
                       f'stroke="#fff" stroke-width="1.5" style="{delay}"/>')

    # nave original: triângulo com asas e chama
    out.append(f'<g id="ship"><g transform="translate(0 {ship_y})">'
               '<polygon id="flame" points="-3,9 3,9 0,17" fill="#888"/>'
               '<polygon points="0,-12 9,9 0,4 -9,9" fill="#fff"/>'
               '<polygon points="0,-4 3,4 -3,4" fill="#000"/>'
               '</g></g>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    if sys.argv[1] == "--demo":
        weeks, years = demo(), (2019, 2026)
    else:
        weeks, years = fetch(sys.argv[1], os.environ["GITHUB_TOKEN"])
    os.makedirs(os.path.dirname(sys.argv[2]) or ".", exist_ok=True)
    open(sys.argv[2], "w", encoding="utf-8").write(build(weeks, years))
    print("ok", sys.argv[2])
