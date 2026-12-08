import json
import os
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "BIRDY141")
TOKEN = os.environ["GITHUB_TOKEN"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
    }
    pullRequests {
      totalCount
    }
    issues {
      totalCount
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: UPDATED_AT, direction: DESC}) {
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
  }
}
"""


def fetch_github_data():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8"),
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "BIRDY141-Profile-Stats",
        },
    )
    with urllib.request.urlopen(req) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if "errors" in payload:
        raise RuntimeError(payload["errors"])
    return payload["data"]["user"]


def calc_rank(commits, stars, prs, issues):
    score = commits * 1.0 + stars * 4.0 + prs * 3.0 + issues * 1.5
    if score >= 500:
        return "S"
    if score >= 250:
        return "A+"
    if score >= 120:
        return "A"
    if score >= 50:
        return "B+"
    return "B"


def render_stats_svg(commits, stars, prs, issues, rank):
    return f"""<svg width="450" height="195" viewBox="0 0 450 195" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="450" y2="195" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0D1117"/>
      <stop offset="100%" stop-color="#1A0B0E"/>
    </linearGradient>
    <linearGradient id="accent" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#EF4444"/>
      <stop offset="100%" stop-color="#991B1B"/>
    </linearGradient>
  </defs>
  <rect x="0.5" y="0.5" width="449" height="194" rx="12" fill="url(#bg)" stroke="#7F1D1D" stroke-width="1"/>
  <text x="25" y="36" fill="#EF4444" font-family="Segoe UI, Ubuntu, Sans-Serif" font-size="18" font-weight="700">Seif Eldeen's GitHub Stats</text>

  <g font-family="Segoe UI, Ubuntu, Sans-Serif" font-size="14">
    <text x="25" y="72" fill="#D1D5DB">Total Commits</text>
    <text x="235" y="72" fill="#FFFFFF" font-weight="700" text-anchor="end">{commits:,}</text>

    <text x="25" y="102" fill="#D1D5DB">Total Stars Earned</text>
    <text x="235" y="102" fill="#FFFFFF" font-weight="700" text-anchor="end">{stars:,}</text>

    <text x="25" y="132" fill="#D1D5DB">Total Pull Requests</text>
    <text x="235" y="132" fill="#FFFFFF" font-weight="700" text-anchor="end">{prs:,}</text>

    <text x="25" y="162" fill="#D1D5DB">Total Issues Opened</text>
    <text x="235" y="162" fill="#FFFFFF" font-weight="700" text-anchor="end">{issues:,}</text>
  </g>

  <circle cx="355" cy="108" r="44" stroke="#2D1519" stroke-width="7" fill="none"/>
  <circle cx="355" cy="108" r="44" stroke="url(#accent)" stroke-width="7" stroke-dasharray="235 45" stroke-linecap="round" fill="none" transform="rotate(-90 355 108)"/>
  <text x="355" y="117" fill="#FFFFFF" font-family="Segoe UI, Ubuntu, Sans-Serif" font-size="26" font-weight="700" text-anchor="middle">{rank}</text>
</svg>
"""


def render_langs_svg(lang_totals):
    total = sum(v["size"] for v in lang_totals.values()) or 1
    top = sorted(lang_totals.items(), key=lambda x: x[1]["size"], reverse=True)[:5]

    bar_width = 400
    x_cursor = 25.0
    bar_rects = []
    legend_items = []

    for idx, (name, info) in enumerate(top):
        pct = (info["size"] / total) * 100
        seg_w = max(4.0, (info["size"] / total) * bar_width)
        color = info["color"] or "#EF4444"
        bar_rects.append(
            f'<rect x="{x_cursor:.1f}" y="58" width="{seg_w:.1f}" height="10" fill="{color}"/>'
        )
        x_cursor += seg_w

        col = idx % 2
        row = idx // 2
        lx = 25 + col * 205
        ly = 102 + row * 28
        legend_items.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{color}"/>'
            f'<text x="{lx + 18}" y="{ly}" fill="#E5E7EB" font-family="Segoe UI, Ubuntu, Sans-Serif" font-size="13">'
            f'{name} <tspan fill="#9CA3AF">{pct:.1f}%</tspan></text>'
        )

    return f"""<svg width="450" height="195" viewBox="0 0 450 195" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="bg2" x1="0" y1="0" x2="450" y2="195" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0D1117"/>
      <stop offset="100%" stop-color="#1A0B0E"/>
    </linearGradient>
    <clipPath id="barClip">
      <rect x="25" y="58" width="400" height="10" rx="5"/>
    </clipPath>
  </defs>
  <rect x="0.5" y="0.5" width="449" height="194" rx="12" fill="url(#bg2)" stroke="#7F1D1D" stroke-width="1"/>
  <text x="25" y="36" fill="#EF4444" font-family="Segoe UI, Ubuntu, Sans-Serif" font-size="18" font-weight="700">Most Used Languages</text>
  <g clip-path="url(#barClip)">
    {"".join(bar_rects)}
  </g>
  {"".join(legend_items)}
</svg>
"""


def main():
    user = fetch_github_data()
    contrib = user["contributionsCollection"]
    commits = contrib["totalCommitContributions"] + contrib["restrictedContributionsCount"]
    prs = user["pullRequests"]["totalCount"]
    issues = user["issues"]["totalCount"]

    stars = 0
    lang_totals = {}
    for repo in user["repositories"]["nodes"]:
        stars += repo["stargazerCount"]
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            color = edge["node"]["color"]
            if name not in lang_totals:
                lang_totals[name] = {"size": 0, "color": color}
            lang_totals[name]["size"] += edge["size"]

    rank = calc_rank(commits, stars, prs, issues)

    os.makedirs("dist", exist_ok=True)
    with open("dist/stats.svg", "w", encoding="utf-8") as f:
        f.write(render_stats_svg(commits, stars, prs, issues, rank))
    with open("dist/top-langs.svg", "w", encoding="utf-8") as f:
        f.write(render_langs_svg(lang_totals))


if __name__ == "__main__":
    main()
