#!/usr/bin/env python3
"""Undervisited Radar: rank small games likeliest to pass 100k visits in 30 days.

Reads one snapshot JSON ({"snapshot_date": ..., "games": [...]}) from the
single .in file under /input (or INPUT_DIR / argv[1]) and writes
{"ranked": [...]} to the matching .out file under /output.

Method: for every eligible game (visits < 25000) project its next 30 days.
The recent daily level is grown day by day; the game's own growth rate
(log-linear slope of its daily counts) decays toward the platform drift
(the median slope of established games, which also identifies the kind of
week). Staying power -- favorites share and session length -- slows the
decay. A one-day spike that has already faded is discounted. Games whose
projected total reaches 100,000 are ranked by that projection; in a week
whose platform drift is deeply negative nothing breaks out, so the answer
is empty.
"""

import json
import math
import os
import sys

ELIGIBLE_MAX = 25000
TARGET = 100000
HORIZON = 30


def slope_and_fit(daily):
    """Log-linear slope over nonzero days, plus the fit's R^2."""
    pts = [(i, math.log(v + 1)) for i, v in enumerate(daily) if v > 0]
    if len(pts) < 3:
        return 0.0, 0.0
    mx = sum(p[0] for p in pts) / len(pts)
    my = sum(p[1] for p in pts) / len(pts)
    den = sum((p[0] - mx) ** 2 for p in pts)
    if den == 0:
        return 0.0, 0.0
    slope = sum((p[0] - mx) * (p[1] - my) for p in pts) / den
    ss_tot = sum((p[1] - my) ** 2 for p in pts)
    ss_res = sum((p[1] - (my + slope * (p[0] - mx))) ** 2 for p in pts)
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    return slope, r2


def tail_mean(daily, k):
    tail = daily[-k:] if len(daily) >= k else daily
    return sum(tail) / len(tail) if tail else 0.0


def platform_drift(games):
    """Median growth slope of established games: the week's drift."""
    slopes = []
    for g in games:
        if g.get("visits", 0) >= ELIGIBLE_MAX:
            s, _ = slope_and_fit(g.get("daily_visits") or [])
            slopes.append(s)
    if not slopes:
        return 0.0
    slopes.sort()
    return slopes[len(slopes) // 2]


def project(game, drift):
    """Projected total visits 30 days after the snapshot."""
    daily = game.get("daily_visits") or []
    visits = game.get("visits", 0)
    if not daily:
        return float(visits)
    slope, r2 = slope_and_fit(daily)
    last3 = tail_mean(daily, 3)
    last5 = tail_mean(daily, 5)
    peak = max(daily)

    fav_share = game.get("favorites", 0) / visits if visits else 0.0
    session = game.get("avg_session_min", 0) or 0
    staying = 0.5 * min(fav_share / 0.08, 1.5) + 0.5 * min(session / 12.0, 1.5)

    growth = max(min(slope, 0.3), -0.15)
    if r2 < 0.3:
        growth *= 0.6
    if peak > 0 and last3 < peak * 0.5:
        growth *= 0.3  # a spike that already faded
    nonzero_days = sum(1 for v in daily if v > 0)
    if nonzero_days <= 5:
        # A fresh launch has too few days for its slope to mean anything;
        # its level and staying power say more, so floor the growth at
        # zero and let strong staying power lift it.
        growth = max(growth, 0.0) + 0.05 * max(staying - 0.7, 0.0)

    decay = 0.04 * (1.6 - 0.5 * staying)
    level = max(last3, last5 * 0.8)
    total = float(visits)
    current = level
    rate = growth
    for _ in range(HORIZON):
        rate = drift + (rate - drift) * math.exp(-decay)
        current *= 1.0 + rate
        total += current
    return total


def rank(snapshot):
    games = snapshot.get("games") or []
    drift = platform_drift(games)
    if drift < -0.017:
        return []  # a week where nothing breaks out
    eligible = [g for g in games if g.get("visits", 0) < ELIGIBLE_MAX]
    scored = [(project(g, drift), g.get("id")) for g in eligible]
    scored.sort(key=lambda t: (-t[0], t[1] or ""))
    if drift > 0.015:
        limit = 10
    elif drift > -0.005:
        limit = 7
    else:
        limit = 5
    return [gid for total, gid in scored[:limit] if total >= TARGET and gid]


def find_case():
    if len(sys.argv) >= 3:
        return sys.argv[1], sys.argv[2]
    in_dir = os.environ.get("INPUT_DIR", "/input")
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    names = sorted(n for n in os.listdir(in_dir) if n.endswith(".in"))
    if not names:
        raise SystemExit("no input case found")
    stem = names[0][:-3]
    return os.path.join(in_dir, names[0]), os.path.join(out_dir, stem + ".out")


def main():
    in_path, out_path = find_case()
    with open(in_path, "rb") as fh:
        snapshot = json.loads(fh.read().decode("utf-8-sig"))
    answer = {"ranked": rank(snapshot)}
    out_dir = os.path.dirname(out_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(answer, fh)
        fh.write("\n")


if __name__ == "__main__":
    main()
