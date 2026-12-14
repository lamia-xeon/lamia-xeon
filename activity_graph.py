"""Generate activity-graph.svg (last 12 months of daily contributions) from the GitHub GraphQL API."""
import json, os, sys, urllib.request
from datetime import datetime, timedelta, timezone

USER = os.environ.get("GH_USER", "lamia-xeon")
OUT = os.environ.get("OUT", "activity-graph.svg")
QUERY = """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){contributionsCollection(from:$f,to:$t){
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""

def fetch():
    now = datetime.now(timezone.utc)
    body = json.dumps({"query": QUERY, "variables": {"u": USER, "f": (now - timedelta(days=364)).isoformat(), "t": now.isoformat()}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body, {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
    cal = json.load(urllib.request.urlopen(req))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
    return days, cal["totalContributions"]

def render(days, total):
    W, H, L, R, T, B = 900, 300, 48, 24, 56, 44
    pw, ph = W - L - R, H - T - B
    n = len(days); mx = max(max(c for _, c in days), 4)
    step = 1 if mx <= 8 else 2 if mx <= 16 else 5 if mx <= 40 else 10
    top = ((mx + step - 1) // step) * step
    X = lambda i: L + pw * i / max(n - 1, 1)
    Y = lambda v: T + ph * (1 - v / top)
    pts = [(X(i), Y(c)) for i, (_, c) in enumerate(days)]
    line = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    area = f"{line} L{pts[-1][0]:.1f} {T+ph} L{pts[0][0]:.1f} {T+ph} Z"
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{USER} GitHub contributions, last 12 months: {total} total">',
         '<defs><linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7c5cc4" stop-opacity="0.35"/><stop offset="1" stop-color="#7c5cc4" stop-opacity="0.02"/></linearGradient></defs>',
         f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="14" fill="#f5f7ff" stroke="#dbe1f5"/>',
         '<g font-family="Segoe UI, Helvetica, Arial, sans-serif">',
         f'<text x="{L}" y="32" font-size="16" font-weight="700" fill="#1f2547">Contributions in the last 12 months</text>',
         f'<text x="{W-R}" y="32" font-size="14" text-anchor="end" fill="#4b5275">{total} total</text>']
    for v in range(0, top + 1, step):
        o.append(f'<line x1="{L}" y1="{Y(v):.1f}" x2="{W-R}" y2="{Y(v):.1f}" stroke="#dbe1f5"/>')
        o.append(f'<text x="{L-8}" y="{Y(v)+4:.1f}" font-size="11" text-anchor="end" fill="#4b5275">{v}</text>')
    last = None
    for i, (d, _) in enumerate(days):
        dt = datetime.strptime(d, "%Y-%m-%d")
        if dt.month != last and dt.day <= 7 and X(i) < W - R - 20:
            o.append(f'<text x="{X(i):.1f}" y="{H-18}" font-size="11" text-anchor="middle" fill="#4b5275">{dt:%b}</text>'); last = dt.month
    o += [f'<path d="{area}" fill="url(#a)"/>', f'<path d="{line}" fill="none" stroke="#7c5cc4" stroke-width="2" stroke-linejoin="round"/>', '</g></svg>']
    return "\n".join(o) + "\n"

if __name__ == "__main__":
    days, total = fetch()
    open(OUT, "w").write(render(days, total))
    print(f"wrote {OUT}: {len(days)} days, {total} contributions")
