"""Generate dual-theme animated profile metrics SVGs from GitHub GraphQL."""

from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import subprocess
import urllib.request

USERNAME = "SyukurGit"
ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(privacy: PUBLIC, ownerAffiliations: OWNER, isFork: false) {
      totalCount
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""

THEMES = {
    "dark": {
        "card_bg": "#0F1923",
        "card_bg_alt": "#12212F",
        "border": "#233B4D",
        "accent_bar": "#5FA8CC",
        "eyebrow": "#7CC0DF",
        "value": "#F0F6FC",
        "muted": "#8B949E",
        "emerald": "#34D399",
        "emerald_bg": "#102C24",
        "bar_dim": "#1E3A4D",
        "bar_mid": "#2F6B8A",
        "bar_hi": "#5FA8CC",
    },
    "light": {
        "card_bg": "#FFFFFF",
        "card_bg_alt": "#F7F8FA",
        "border": "#DDE3E8",
        "accent_bar": "#2F6B8A",
        "eyebrow": "#2F6B8A",
        "value": "#112A3A",
        "muted": "#667085",
        "emerald": "#26725A",
        "emerald_bg": "#E6F4EF",
        "bar_dim": "#DCE7EC",
        "bar_mid": "#5FA8CC",
        "bar_hi": "#112A3A",
    },
}


def resolve_token() -> str:
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        return token
    out = subprocess.check_output(["gh", "auth", "token"], text=True)
    return out.strip()


def fetch_github_metrics(token: str) -> dict:
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "syukurgit-profile-automation",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")

    user = data["data"]["user"]
    contrib = user["contributionsCollection"]
    cal = contrib["contributionCalendar"]

    # Bucket last 52 weeks into 12 chronological activity slices for crisp sparkline bars
    days = [d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]]
    recent_days = days[-360:] if len(days) >= 360 else days
    bucket_size = max(1, len(recent_days) // 12)
    buckets = []
    for i in range(0, len(recent_days), bucket_size):
        buckets.append(sum(recent_days[i : i + bucket_size]))
    buckets = buckets[-12:]
    while len(buckets) < 12:
        buckets.insert(0, 0)

    return {
        "total_contributions": cal["totalContributions"],
        "total_commits": contrib["totalCommitContributions"],
        "public_repos": user["repositories"]["totalCount"],
        "buckets": buckets,
        "updated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
    }


def build_sparkline(buckets: list[int], theme: dict, origin_x: int, baseline_y: int) -> str:
    peak = max(max(buckets), 1)
    max_h = 34
    bars = []
    for idx, val in enumerate(buckets):
        ratio = val / peak
        h = max(4, round(ratio * max_h))
        x = origin_x + idx * 9
        y = baseline_y - h
        if ratio >= 0.65:
            color = theme["bar_hi"]
        elif ratio >= 0.3:
            color = theme["bar_mid"]
        else:
            color = theme["bar_dim"]
        delay = round(idx * 0.14, 2)
        bars.append(
            f'<rect x="{x}" y="{y}" width="6" height="{h}" rx="2" fill="{color}" '
            f'class="spark-bar" style="animation-delay:{delay}s"/>'
        )
    return "\n      ".join(bars)


def render_svg(theme_name: str, metrics: dict) -> str:
    t = THEMES[theme_name]
    spark = build_sparkline(metrics["buckets"], t, origin_x=162, baseline_y=76)
    total_contrib_str = f"{metrics['total_contributions']:,}"
    commits_str = f"{metrics['total_commits']:,}"
    repos_str = str(metrics["public_repos"])

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="128" viewBox="0 0 1200 128" fill="none" role="img" aria-label="Muhammad Syukur Engineering Snapshot">
  <defs>
    <style>
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace; }}
      @keyframes pulseDot {{
        0%, 100% {{ opacity: 0.45; }}
        50% {{ opacity: 1; }}
      }}
      @keyframes sparkBreath {{
        0%, 100% {{ opacity: 0.72; }}
        50% {{ opacity: 1; }}
      }}
      .live-dot {{ animation: pulseDot 2.4s ease-in-out infinite; }}
      .spark-bar {{ animation: sparkBreath 3.2s ease-in-out infinite; }}
    </style>
  </defs>

  <!-- Card 1: Dynamic GitHub Activity + Sparkline -->
  <g transform="translate(0, 0)">
    <rect x="0.5" y="1" width="287" height="126" rx="12" fill="{t['card_bg']}" stroke="{t['border']}" stroke-width="1"/>
    <rect x="20" y="1" width="44" height="2.5" rx="1.2" fill="{t['accent_bar']}"/>
    <text x="20" y="30" class="mono" font-size="10.5" font-weight="700" fill="{t['eyebrow']}" letter-spacing="0.8">GITHUB ACTIVITY · 12 MO</text>
    <text x="20" y="74" class="sans" font-size="31" font-weight="800" fill="{t['value']}" letter-spacing="-0.8">{total_contrib_str}</text>
    <g>
      {spark}
    </g>
    <text x="20" y="106" class="sans" font-size="12" font-weight="500" fill="{t['muted']}">{commits_str} commits · {repos_str} original public repos</text>
  </g>

  <!-- Card 2: Production Systems -->
  <g transform="translate(304, 0)">
    <rect x="0.5" y="1" width="287" height="126" rx="12" fill="{t['card_bg']}" stroke="{t['border']}" stroke-width="1"/>
    <rect x="20" y="1" width="44" height="2.5" rx="1.2" fill="{t['emerald']}"/>
    <text x="20" y="30" class="mono" font-size="10.5" font-weight="700" fill="{t['eyebrow']}" letter-spacing="0.8">PRODUCTION SYSTEMS</text>
    <text x="20" y="74" class="sans" font-size="30" font-weight="800" fill="{t['value']}" letter-spacing="-0.7">3 Live</text>
    <rect x="122" y="51" width="70" height="22" rx="11" fill="{t['emerald_bg']}" stroke="{t['emerald']}" stroke-opacity="0.35" stroke-width="1"/>
    <circle cx="135" cy="62" r="3.5" fill="{t['emerald']}" class="live-dot"/>
    <text x="144" y="65.5" class="mono" font-size="10" font-weight="700" fill="{t['emerald']}">ACTIVE</text>
    <text x="20" y="106" class="sans" font-size="12" font-weight="500" fill="{t['muted']}">Dompet Pintar · UIN Library · Pasca</text>
  </g>

  <!-- Card 3: Access Control Research -->
  <g transform="translate(608, 0)">
    <rect x="0.5" y="1" width="287" height="126" rx="12" fill="{t['card_bg']}" stroke="{t['border']}" stroke-width="1"/>
    <rect x="20" y="1" width="44" height="2.5" rx="1.2" fill="{t['accent_bar']}"/>
    <text x="20" y="30" class="mono" font-size="10.5" font-weight="700" fill="{t['eyebrow']}" letter-spacing="0.8">SECURITY VERIFICATION</text>
    <text x="20" y="74" class="sans" font-size="30" font-weight="800" fill="{t['value']}" letter-spacing="-0.7">19 / 19</text>
    <text x="126" y="71" class="mono" font-size="11.5" font-weight="600" fill="{t['muted']}">TEST CASES PASS</text>
    <text x="20" y="106" class="sans" font-size="12" font-weight="500" fill="{t['muted']}">RBAC · Least Privilege · JIT Access (Go)</text>
  </g>

  <!-- Card 4: Verified Credentials -->
  <g transform="translate(912, 0)">
    <rect x="0.5" y="1" width="287" height="126" rx="12" fill="{t['card_bg']}" stroke="{t['border']}" stroke-width="1"/>
    <rect x="20" y="1" width="44" height="2.5" rx="1.2" fill="{t['accent_bar']}"/>
    <text x="20" y="30" class="mono" font-size="10.5" font-weight="700" fill="{t['eyebrow']}" letter-spacing="0.8">VERIFIED CREDENTIAL</text>
    <text x="20" y="72" class="sans" font-size="25" font-weight="800" fill="{t['value']}" letter-spacing="-0.5">IBM Full Stack</text>
    <text x="20" y="106" class="sans" font-size="12" font-weight="500" fill="{t['muted']}">15 Courses · AppSec · Microservices · Go</text>
  </g>
</svg>
"""


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    token = resolve_token()
    metrics = fetch_github_metrics(token)
    for theme_name in ("dark", "light"):
        out_path = ASSETS_DIR / f"metrics-{theme_name}.svg"
        out_path.write_text(render_svg(theme_name, metrics), encoding="utf-8")
        print(f"Wrote {out_path} (contribs={metrics['total_contributions']}, commits={metrics['total_commits']}, repos={metrics['public_repos']})")


if __name__ == "__main__":
    main()
