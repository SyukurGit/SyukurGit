"""Generate dual-theme Apple-minimalist activity spec-bar SVGs from GitHub GraphQL."""

from __future__ import annotations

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
    contributionsCollection {
      contributionCalendar {
        totalContributions
      }
    }
  }
}
"""

THEMES = {
    "dark": {
        "bg": "#161618",
        "border": "#2C2C2E",
        "primary": "#F5F5F7",
        "muted": "#86868B",
    },
    "light": {
        "bg": "#F5F5F7",
        "border": "#E5E5EA",
        "primary": "#1D1D1F",
        "muted": "#6E6E73",
    },
}


def resolve_token() -> str:
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        return token
    out = subprocess.check_output(["gh", "auth", "token"], text=True)
    return out.strip()


def fetch_total_contributions(token: str) -> int:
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

    return int(data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"])


def render_svg(theme_name: str, total_contributions: int) -> str:
    t = THEMES[theme_name]
    contrib_str = f"{total_contributions:,}"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="84" viewBox="0 0 1200 84" fill="none" role="img" aria-label="Muhammad Syukur Engineering Summary">
  <defs>
    <style>
      .sf {{ font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'SF Pro Text', 'Helvetica Neue', Helvetica, Arial, sans-serif; }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="1199" height="83" rx="16" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>

  <line x1="300" y1="18" x2="300" y2="66" stroke="{t['border']}" stroke-width="1"/>
  <line x1="600" y1="18" x2="600" y2="66" stroke="{t['border']}" stroke-width="1"/>
  <line x1="900" y1="18" x2="900" y2="66" stroke="{t['border']}" stroke-width="1"/>

  <text x="150" y="42" class="sf" font-size="24" font-weight="700" fill="{t['primary']}" letter-spacing="-0.6" text-anchor="middle">{contrib_str}</text>
  <text x="150" y="63" class="sf" font-size="12.5" font-weight="400" fill="{t['muted']}" text-anchor="middle">Contributions in the last year</text>

  <text x="450" y="42" class="sf" font-size="24" font-weight="700" fill="{t['primary']}" letter-spacing="-0.6" text-anchor="middle">3</text>
  <text x="450" y="63" class="sf" font-size="12.5" font-weight="400" fill="{t['muted']}" text-anchor="middle">Production systems in use</text>

  <text x="750" y="42" class="sf" font-size="24" font-weight="700" fill="{t['primary']}" letter-spacing="-0.6" text-anchor="middle">19 / 19</text>
  <text x="750" y="63" class="sf" font-size="12.5" font-weight="400" fill="{t['muted']}" text-anchor="middle">Access-control cases verified</text>

  <text x="1050" y="42" class="sf" font-size="24" font-weight="700" fill="{t['primary']}" letter-spacing="-0.6" text-anchor="middle">IBM</text>
  <text x="1050" y="63" class="sf" font-size="12.5" font-weight="400" fill="{t['muted']}" text-anchor="middle">Full Stack Certified · 15 courses</text>
</svg>
"""


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    token = resolve_token()
    total_contributions = fetch_total_contributions(token)
    for theme_name in ("dark", "light"):
        out_path = ASSETS_DIR / f"activity-{theme_name}.svg"
        out_path.write_text(render_svg(theme_name, total_contributions), encoding="utf-8")
        print(f"Wrote {out_path} (contribs={total_contributions})")


if __name__ == "__main__":
    main()
