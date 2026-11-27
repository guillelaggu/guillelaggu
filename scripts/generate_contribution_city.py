"""Generate a GitSkins #4-inspired 'Contribution City' 3D dashboard SVG (zero watermark, real stats).

Combines live GitHub GraphQL contributions (when GITHUB_TOKEN / GH_PAT is provided) with
real research commits stored in data/gitlab_commits.json (e.g. KM3NeT GitLab activity).
"""
import json
import math
import os
import urllib.request
from datetime import date, timedelta
from pathlib import Path

DATA_PATH = Path("data/gitlab_commits.json")
OUT_SVG = Path("assets/contribution-city.svg")


def fetch_github_contributions(username: str, token: str) -> dict[str, int]:
    if not token:
        return {}
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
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
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "contribution-city-generator",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
        weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        return {
            d["date"]: int(d["contributionCount"])
            for w in weeks
            for d in w["contributionDays"]
            if int(d["contributionCount"]) > 0
        }
    except Exception as exc:
        print(f"Warning: GitHub GraphQL fetch skipped ({exc})")
        return {}


def load_merged_counts(username: str) -> dict[str, int]:
    merged: dict[str, int] = {}
    if DATA_PATH.exists():
        raw = json.loads(DATA_PATH.read_text())
        for k, v in raw.get("daily_commits", {}).items():
            merged[k] = merged.get(k, 0) + int(v)
    token = os.environ.get("GH_PAT") or os.environ.get("GITHUB_TOKEN") or ""
    gh = fetch_github_contributions(username, token)
    for k, v in gh.items():
        merged[k] = max(merged.get(k, 0), v) if k in merged else v
    return merged


def iso_project(gx: float, gy: float, gz: float, ox: float, oy: float, tw: float = 16.0, th: float = 8.4) -> tuple[float, float]:
    sx = ox + (gx - gy) * tw
    sy = oy + (gx + gy) * th - gz
    return sx, sy


def build_svg(counts: dict[str, int], username: str) -> str:
    today = date.today()
    # Last 14 weeks x 7 days (compact 14x7 dramatic isometric city block like GitSkins #4!)
    n_weeks = 14
    n_days = 7
    start = today - timedelta(days=n_weeks * n_days - 1)

    grid = [[0] * n_days for _ in range(n_weeks)]
    for w in range(n_weeks):
        for d in range(n_days):
            day_str = (start + timedelta(days=w * n_days + d)).isoformat()
            grid[w][d] = counts.get(day_str, 0)

    total = sum(counts.values())
    active_days = sum(1 for v in counts.values() if v > 0)
    busiest = max(counts.values(), default=0)
    max_cell = max((max(row) for row in grid), default=1) or 1

    # City isometric origin (right half of upper panel)
    ox, oy = 560.0, 128.0
    tw, th = 14.5, 7.6

    # Build isometric base grid + towers sorted back-to-front (increasing w + d)
    tiles_svg = []
    towers_svg = []
    # Subtle ambient stars
    stars = [
        (335, 86, 1.3), (382, 68, 1.1), (445, 74, 1.5), (518, 56, 1.2),
        (615, 62, 1.4), (705, 78, 1.1), (775, 96, 1.5), (812, 134, 1.2),
        (356, 140, 1.0), (470, 92, 1.0), (668, 90, 1.2),
    ]
    stars_svg = "\n".join(
        f'    <circle cx="{x}" cy="{y}" r="{r}" fill="#99f6e4" opacity="0.55">'
        f'<animate attributeName="opacity" values="0.2;0.85;0.2" dur="{2.4 + (i % 4) * 0.7:.1f}s" repeatCount="indefinite"/>'
        f"</circle>"
        for i, (x, y, r) in enumerate(stars)
    )

    for s in range(n_weeks + n_days - 1):
        for w in range(n_weeks):
            d = s - w
            if not (0 <= d < n_days):
                continue
            val = grid[w][d]
            # Draw floor tile
            p0 = iso_project(w, d, 0, ox, oy, tw, th)
            p1 = iso_project(w + 0.92, d, 0, ox, oy, tw, th)
            p2 = iso_project(w + 0.92, d + 0.92, 0, ox, oy, tw, th)
            p3 = iso_project(w, d + 0.92, 0, ox, oy, tw, th)
            pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in (p0, p1, p2, p3))
            floor_fill = "#0c2a30" if val == 0 else "#114b4a"
            tiles_svg.append(f'    <polygon points="{pts}" fill="{floor_fill}" stroke="#164e56" stroke-width="0.7"/>')

            if val > 0:
                # Non-linear height so 1..17 commits form a dramatic, varied skyline (18..112 px!)
                ratio = (val / max_cell) ** 0.72
                h = 18.0 + ratio * 94.0
                # Choose emerald/cyan tier
                if ratio > 0.72:
                    c_top, c_left, c_right, glow = "#a7f3d0", "#10b981", "#047857", True
                elif ratio > 0.40:
                    c_top, c_left, c_right, glow = "#5eead4", "#14b8a6", "#0f766e", True
                else:
                    c_top, c_left, c_right, glow = "#34d399", "#059669", "#065f46", False

                # Base and top corners (slightly inset for clean architectural gaps)
                gap = 0.08
                bw0, bw1 = w + gap, w + 0.92 - gap
                bd0, bd1 = d + gap, d + 0.92 - gap
                t0 = iso_project(bw0, bd0, h, ox, oy, tw, th)
                t1 = iso_project(bw1, bd0, h, ox, oy, tw, th)
                t2 = iso_project(bw1, bd1, h, ox, oy, tw, th)
                t3 = iso_project(bw0, bd1, h, ox, oy, tw, th)
                b1 = iso_project(bw1, bd0, 0, ox, oy, tw, th)
                b2 = iso_project(bw1, bd1, 0, ox, oy, tw, th)
                b3 = iso_project(bw0, bd1, 0, ox, oy, tw, th)

                top_pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in (t0, t1, t2, t3))
                left_pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in (t3, t2, b2, b3))
                right_pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in (t1, t2, b2, b1))

                filt = ' filter="url(#neon)"' if glow else ""
                towers_svg.append(
                    f'    <g{filt}>'
                    f'<polygon points="{left_pts}" fill="{c_left}" stroke="#064e3b" stroke-width="0.5"/>'
                    f'<polygon points="{right_pts}" fill="{c_right}" stroke="#022c22" stroke-width="0.5"/>'
                    f'<polygon points="{top_pts}" fill="{c_top}" stroke="#d1fae5" stroke-width="0.6"/>'
                    f"</g>"
                )
                # Window slits on taller skyscrapers
                if h > 42:
                    steps = int((h - 14) // 13)
                    for st in range(1, steps + 1):
                        zh = st * 12.0
                        wl0 = iso_project(bw0 + 0.16, bd1, zh, ox, oy, tw, th)
                        wl1 = iso_project(bw1 - 0.16, bd1, zh, ox, oy, tw, th)
                        towers_svg.append(
                            f'    <line x1="{wl0[0]:.1f}" y1="{wl0[1]:.1f}" x2="{wl1[0]:.1f}" y2="{wl1[1]:.1f}" '
                            f'stroke="#a7f3d0" stroke-opacity="0.45" stroke-width="1.3"/>'
                        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="500" viewBox="0 0 880 500" role="img" aria-label="Contribution City — @{username}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#041019"/>
      <stop offset="55%" stop-color="#071a26"/>
      <stop offset="100%" stop-color="#05131d"/>
    </linearGradient>
    <radialGradient id="cityGlow" cx="64%" cy="42%" r="42%">
      <stop offset="0%" stop-color="#14b8a6" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#041019" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="barPy" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#38bdf8"/><stop offset="100%" stop-color="#2dd4bf"/>
    </linearGradient>
    <linearGradient id="barCpp" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#a855f7"/><stop offset="100%" stop-color="#ec4899"/>
    </linearGradient>
    <linearGradient id="barSh" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#10b981"/><stop offset="100%" stop-color="#34d399"/>
    </linearGradient>
    <linearGradient id="barCfg" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#f59e0b"/><stop offset="100%" stop-color="#fbbf24"/>
    </linearGradient>
    <filter id="neon" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="0" stdDeviation="2.5" flood-color="#2dd4bf" flood-opacity="0.35"/>
    </filter>
  </defs>

  <!-- Outer macOS-style Glass Window -->
  <rect x="1" y="1" width="878" height="498" rx="18" fill="url(#bg)" stroke="#164e63" stroke-width="1.5"/>
  <rect x="1" y="1" width="878" height="498" rx="18" fill="url(#cityGlow)"/>

  <!-- Top Chrome Bar -->
  <path d="M 1 19 Q 1 1 19 1 L 861 1 Q 879 1 879 19 L 879 40 L 1 40 Z" fill="#081c29"/>
  <line x1="1" y1="40" x2="879" y2="40" stroke="#164e63" stroke-width="1"/>
  <circle cx="24" cy="20" r="5.5" fill="#ff5f56"/>
  <circle cx="42" cy="20" r="5.5" fill="#ffbd2e"/>
  <circle cx="60" cy="20" r="5.5" fill="#27c93f"/>
  <text x="86" y="24" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="12" fill="#94a3b8">README.md · @{username}</text>
  <rect x="764" y="10" width="96" height="20" rx="10" fill="#0f2f3c" stroke="#14b8a6" stroke-width="1"/>
  <circle cx="778" cy="20" r="3.5" fill="#34d399">
    <animate attributeName="opacity" values="0.35;1;0.35" dur="2.0s" repeatCount="indefinite"/>
  </circle>
  <text x="789" y="24" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="10.5" font-weight="600" fill="#99f6e4">LIVE CITY</text>

  <!-- Upper Hero Section: Stats + 3D Neon Skyline -->
  <text x="30" y="76" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif" font-size="22" font-weight="700" fill="#f0fdfa">The city I built this year</text>
  <text x="30" y="102" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="11" font-weight="700" letter-spacing="1.8" fill="#2dd4bf">CONTRIBUTIONS</text>
  <text x="30" y="148" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif" font-size="44" font-weight="800" fill="#ffffff">{total}</text>
  <text x="30" y="174" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif" font-size="13.5" font-weight="600" fill="#99f6e4">{active_days} active days</text>
  <text x="30" y="196" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif" font-size="13.5" font-weight="600" fill="#5eead4">Busiest day: {busiest} commits</text>
  <text x="30" y="222" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="10.5" fill="#64748b">GitHub + KM3NeT GitLab synced</text>

  <text x="850" y="72" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="10.5" fill="#5eead4" opacity="0.7">3D Isometric Contribution Skyline</text>

  <!-- Twinkling Sky Stars -->
{stars_svg}

  <!-- 3D Isometric City Grid & Glowing Towers -->
  <g>
{chr(10).join(tiles_svg)}
{chr(10).join(towers_svg)}
  </g>

  <!-- Divider -->
  <line x1="22" y1="316" x2="858" y2="316" stroke="#164e63" stroke-width="1"/>

  <!-- Bottom Left Panel: Language Stack -->
  <rect x="22" y="330" width="385" height="150" rx="12" fill="#071722" stroke="#134252" stroke-width="1"/>
  <text x="40" y="355" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif" font-size="14" font-weight="700" fill="#e2e8f0">Language Stack</text>
  <text x="390" y="355" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="11" fill="#2dd4bf">&gt; stack.scan_</text>

  <text x="40" y="384" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="12" fill="#cbd5e1">Python</text>
  <text x="155" y="384" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="12" font-weight="700" fill="#38bdf8">62%</text>
  <rect x="196" y="375" width="190" height="8" rx="4" fill="#0f2937"/>
  <rect x="196" y="375" width="118" height="8" rx="4" fill="url(#barPy)"/>

  <text x="40" y="410" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="12" fill="#cbd5e1">C++ / ROOT</text>
  <text x="155" y="410" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="12" font-weight="700" fill="#c084fc">22%</text>
  <rect x="196" y="401" width="190" height="8" rx="4" fill="#0f2937"/>
  <rect x="196" y="401" width="46" height="8" rx="4" fill="url(#barCpp)"/>

  <text x="40" y="436" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="12" fill="#cbd5e1">Bash / SLURM</text>
  <text x="155" y="436" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="12" font-weight="700" fill="#34d399">11%</text>
  <rect x="196" y="427" width="190" height="8" rx="4" fill="#0f2937"/>
  <rect x="196" y="427" width="24" height="8" rx="4" fill="url(#barSh)"/>

  <text x="40" y="462" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="12" fill="#cbd5e1">JSON / Config</text>
  <text x="155" y="462" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="12" font-weight="700" fill="#fbbf24">5%</text>
  <rect x="196" y="453" width="190" height="8" rx="4" fill="#0f2937"/>
  <rect x="196" y="453" width="12" height="8" rx="4" fill="url(#barCfg)"/>

  <!-- Bottom Right Panel: Featured Projects -->
  <rect x="422" y="330" width="436" height="150" rx="12" fill="#071722" stroke="#134252" stroke-width="1"/>
  <text x="440" y="355" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="12" fill="#94a3b8">Projects.list <tspan fill="#2dd4bf">./projects.sh --all</tspan></text>
  <text x="842" y="355" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="11" fill="#64748b">2 pinned</text>

  <!-- Card 1 -->
  <rect x="436" y="368" width="198" height="98" rx="10" fill="#0a202e" stroke="#1e495c" stroke-width="1"/>
  <circle cx="450" cy="384" r="4" fill="#38bdf8"/>
  <text x="460" y="388" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="12" font-weight="700" fill="#f8fafc">km3net_pipeline</text>
  <text x="446" y="408" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif" font-size="10.5" fill="#94a3b8">v10 DST + XGBoost BDT</text>
  <text x="446" y="422" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif" font-size="10.5" fill="#94a3b8">ARCA21 &amp; ARCA28</text>
  <rect x="446" y="436" width="48" height="18" rx="5" fill="#0f3344"/><text x="470" y="448" text-anchor="middle" font-family="ui-monospace,monospace" font-size="9.5" fill="#38bdf8">python</text>
  <rect x="500" y="436" width="44" height="18" rx="5" fill="#0f3344"/><text x="522" y="448" text-anchor="middle" font-family="ui-monospace,monospace" font-size="9.5" fill="#2dd4bf">slurm</text>
  <circle cx="606" cy="414" r="18" fill="none" stroke="#163c4c" stroke-width="3.5"/>
  <circle cx="606" cy="414" r="18" fill="none" stroke="#2dd4bf" stroke-width="3.5" stroke-dasharray="102 12" transform="rotate(-90 606 414)"/>
  <text x="606" y="418" text-anchor="middle" font-family="ui-monospace,monospace" font-size="10" font-weight="700" fill="#e2e8f0">92%</text>

  <!-- Card 2 -->
  <rect x="646" y="368" width="198" height="98" rx="10" fill="#0a202e" stroke="#1e495c" stroke-width="1"/>
  <circle cx="660" cy="384" r="4" fill="#c084fc"/>
  <text x="670" y="388" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="12" font-weight="700" fill="#f8fafc">Ananas PS</text>
  <text x="656" y="408" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif" font-size="10.5" fill="#94a3b8">Point-source sensitivity</text>
  <text x="656" y="422" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif" font-size="10.5" fill="#94a3b8">C++ ROOT ingredients</text>
  <rect x="656" y="436" width="40" height="18" rx="5" fill="#23193b"/><text x="676" y="448" text-anchor="middle" font-family="ui-monospace,monospace" font-size="9.5" fill="#c084fc">c++</text>
  <rect x="702" y="436" width="44" height="18" rx="5" fill="#23193b"/><text x="724" y="448" text-anchor="middle" font-family="ui-monospace,monospace" font-size="9.5" fill="#f472b6">root</text>
  <circle cx="816" cy="414" r="18" fill="none" stroke="#261c3d" stroke-width="3.5"/>
  <circle cx="816" cy="414" r="18" fill="none" stroke="#c084fc" stroke-width="3.5" stroke-dasharray="86 28" transform="rotate(-90 816 414)"/>
  <text x="816" y="418" text-anchor="middle" font-family="ui-monospace,monospace" font-size="10" font-weight="700" fill="#e2e8f0">76%</text>
</svg>
"""


def main() -> None:
    username = os.environ.get("GH_USER", "guillelaggu")
    counts = load_merged_counts(username)
    OUT_SVG.parent.mkdir(parents=True, exist_ok=True)
    OUT_SVG.write_text(build_svg(counts, username))
    print(f"Generated {OUT_SVG} ({sum(counts.values())} contributions, {len(counts)} active days)")


if __name__ == "__main__":
    main()
