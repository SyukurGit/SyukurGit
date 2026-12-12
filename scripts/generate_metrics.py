"""Generate bright studio engineering metrics strip SVG from GitHub GraphQL."""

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
    repositories(privacy: PUBLIC) {
      totalCount
    }
  }
}
"""


def resolve_token() -> str:
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        return token
    out = subprocess.check_output(["gh", "auth", "token"], text=True)
    return out.strip()


def fetch_profile_metrics(token: str) -> tuple[int, int]:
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
    total_contributions = int(user["contributionsCollection"]["contributionCalendar"]["totalContributions"])
    public_repos = int(user["repositories"]["totalCount"])
    return total_contributions, public_repos


def render_svg(total_contributions: int, public_repos: int) -> str:
    contrib_str = f"{total_contributions:,}"
    repos_str = f"{public_repos:,}"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="106" viewBox="0 0 860 106" fill="none" role="img" aria-label="Muhammad Syukur Software Engineering Metrics and Credentials">
  <defs>
    <linearGradient id="stripBg" x1="0" y1="0" x2="860" y2="106" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="100%" stop-color="#F8FAFC"/>
    </linearGradient>
    <style>
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'SF Pro Display', 'Segoe UI', Helvetica, Arial, sans-serif; }}
      @keyframes pulseDot {{
        0% {{ transform: scale(1); opacity: 0.65; }}
        70%, 100% {{ transform: scale(2.4); opacity: 0; }}
      }}
      .sync-ring {{
        transform-box: fill-box;
        transform-origin: center;
        animation: pulseDot 2.4s cubic-bezier(0.23, 1, 0.32, 1) infinite;
      }}
      @media (prefers-reduced-motion: reduce) {{
        .sync-ring {{
          animation: none;
          opacity: 0.25;
          transform: scale(1.6);
        }}
      }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="859" height="105" rx="16" fill="url(#stripBg)" stroke="#DCE2EC" stroke-width="1"/>
  <line x1="18" y1="1.5" x2="842" y2="1.5" stroke="#FFFFFF" stroke-width="1"/>

  <!-- 3 Crisp Vertical Dividers -->
  <line x1="215" y1="20" x2="215" y2="86" stroke="#E2E8F0" stroke-width="1"/>
  <line x1="430" y1="20" x2="430" y2="86" stroke="#E2E8F0" stroke-width="1"/>
  <line x1="645" y1="20" x2="645" y2="86" stroke="#E2E8F0" stroke-width="1"/>

  <!-- Cell 1: GitHub 12M Contributions -->
  <circle cx="70" cy="27.5" r="2.8" fill="#2563EB" class="sync-ring"/>
  <circle cx="70" cy="27.5" r="2.8" fill="#2563EB"/>
  <text x="78" y="31" class="sans" font-size="10" font-weight="700" fill="#64748B" letter-spacing="0.7">GITHUB · 12M</text>
  <text x="107.5" y="61" class="sans" font-size="24" font-weight="800" fill="#0F172A" letter-spacing="-0.6" text-anchor="middle">{contrib_str}</text>
  <text x="107.5" y="83" class="sans" font-size="11.5" font-weight="500" fill="#475569" text-anchor="middle">Yearly code contributions</text>

  <!-- Cell 2: Production Systems -->
  <circle cx="287" cy="27.5" r="2.8" fill="#10B981"/>
  <text x="295" y="31" class="sans" font-size="10" font-weight="700" fill="#64748B" letter-spacing="0.7">PRODUCTION</text>
  <text x="322.5" y="61" class="sans" font-size="24" font-weight="800" fill="#0F172A" letter-spacing="-0.6" text-anchor="middle">3+ Systems</text>
  <text x="322.5" y="83" class="sans" font-size="11.5" font-weight="500" fill="#475569" text-anchor="middle">Live web &amp; backend apps</text>

  <!-- Cell 3: Public Codebase -->
  <circle cx="500" cy="27.5" r="2.8" fill="#2563EB"/>
  <text x="508" y="31" class="sans" font-size="10" font-weight="700" fill="#64748B" letter-spacing="0.7">PUBLIC CODE</text>
  <text x="537.5" y="61" class="sans" font-size="24" font-weight="800" fill="#0F172A" letter-spacing="-0.6" text-anchor="middle">{repos_str} Repos</text>
  <text x="537.5" y="83" class="sans" font-size="11.5" font-weight="500" fill="#475569" text-anchor="middle">Go, TypeScript, PHP &amp; Python</text>

  <!-- Cell 4: Verified Credentials -->
  <circle cx="715" cy="27.5" r="2.8" fill="#D97706"/>
  <text x="723" y="31" class="sans" font-size="10" font-weight="700" fill="#64748B" letter-spacing="0.7">CREDENTIALS</text>
  <text x="752.5" y="61" class="sans" font-size="23" font-weight="800" fill="#0F172A" letter-spacing="-0.6" text-anchor="middle">IBM Full Stack</text>
  <text x="752.5" y="83" class="sans" font-size="11.5" font-weight="500" fill="#475569" text-anchor="middle">B.Sc. in IT · GPA 3.64</text>
</svg>
"""


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    token = resolve_token()
    total_contributions, public_repos = fetch_profile_metrics(token)
    out_path = ASSETS_DIR / "activity.svg"
    out_path.write_text(render_svg(total_contributions, public_repos), encoding="utf-8")
    print(f"Wrote {out_path} (contribs={total_contributions}, public_repos={public_repos})")


if __name__ == "__main__":
    main()
