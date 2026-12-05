"""Undervisited Radar - which small games pass 100k visits in 30 days?

Idea, checked against the kit's twelve practice snapshots:
  A breakout looks like steady exponential growth, not a one-day spike.
  So each eligible game (under 25,000 visits) gets a log-linear fit over
  its nonzero daily counts. Smooth fits (small residuals, rises spread
  across the last week, no single day carrying the week) are trusted;
  spiky or flat games are not.
  Trusted games are projected 30 days ahead at a damped growth rate -
  the raw slope overstates what a game sustains, and a short history is
  shrunk toward flat harder than a long one. The score is that projected
  gain over the visits still needed to reach 100,000, nudged by staying
  power: favorites share and average session length.
  The kind of week is read off established games (25,000+ visits): their
  median drift says whether the platform is rising, flat, or falling.
  A falling platform means nothing breaks out, so the answer is empty.
  Quiet weeks allow few picks and normal weeks a few more, because a
  wrong extra pick dilutes the score; on a viral week ten picks cost
  nothing extra, since the score denominator stops at ten ranks.

Reads /input/<id>.in, writes {"ranked": [...]} to /output/<id>.out.
Stdlib only, deterministic, well under the 2 second cap.
"""
import json
import math
import os
import sys

# Gates a game must pass to be trusted as a smooth grower.
MIN_SLOPE = 0.06        # log-linear daily growth
MAX_RESID = 0.35        # residual spread around the trend
MIN_UPS = 3             # day-over-day rises in the last week
MAX_SPIKE = 0.45        # largest day's share of the last week
MAX_AGE = 100           # days since release

# Projection shaping.
DAMPING = 0.6           # fraction of the observed slope that sustains
SHRINK_DAYS = 10.0      # history length at which shrinkage lifts
RATE_CAP = 0.15         # fastest sustained daily rate credited
FAV_WEIGHT = 2.0        # staying-power nudge from favorites share
SESS_WEIGHT = 0.5       # staying-power nudge from session length
PICK_BAR = 0.6          # projected gain / need required to pick
FALLBACK_PENALTY = 0.25  # distrust factor, viral-week fill only
PICK_LIMITS = {"quiet": 3, "normal": 6, "viral": 10}


def median(values):
    ordered = sorted(values)
    count = len(ordered)
    if count == 0:
        return 0.0
    middle = count // 2
    if count % 2:
        return ordered[middle]
    return 0.5 * (ordered[middle - 1] + ordered[middle])


def features(game):
    """Trend shape of one game, or None when it has no visits at all.

    Fields are read defensively: a missing or odd field must never crash
    the run, because a crash loses the whole case while a defaulted
    field only weakens one game's score.
    """
    daily = game.get("daily_visits") or []
    live_days = [day for day, count in enumerate(daily) if count > 0]
    if not live_days:
        return None
    if len(live_days) >= 3:
        xs = live_days
        ys = [math.log(daily[day] + 1) for day in live_days]
        mean_x = sum(xs) / len(xs)
        mean_y = sum(ys) / len(ys)
        spread = sum((x - mean_x) ** 2 for x in xs)
        if spread:
            slope = sum((x - mean_x) * (y - mean_y)
                        for x, y in zip(xs, ys)) / spread
        else:
            slope = 0.0
        resid = [y - (mean_y + slope * (x - mean_x))
                 for x, y in zip(xs, ys)]
        resid_sd = math.sqrt(sum(r * r for r in resid) / len(resid))
    else:
        slope, resid_sd = 0.0, 0.0
    recent = daily[-7:]
    recent_total = sum(recent)
    spike_share = max(recent) / recent_total if recent_total else 0.0
    rises = sum(1 for t in range(1, len(recent)) if recent[t] > recent[t - 1])
    tail = live_days[-3:]
    level = sum(daily[day] for day in tail) / len(tail)
    visits = game.get("visits", 0)
    fav_share = game.get("favorites", 0) / visits if visits else 0.0
    return {
        "slope": slope,
        "resid_sd": resid_sd,
        "spike_share": spike_share,
        "rises": rises,
        "level": level,
        "live_days": len(live_days),
        "fav_share": min(1.0, max(0.0, fav_share)),
        "session": game.get("avg_session_min", 0.0),
        "age": game.get("days_since_release", 0),
        "need": max(1, 100000 - visits),
    }


def week_kind(games):
    """Platform drift, from established games only."""
    growths, slopes = [], []
    for game in games:
        if game.get("visits", 0) < 25000:
            continue
        daily = game.get("daily_visits") or []
        half = len(daily) // 2
        if half == 0:
            continue
        earlier = sum(daily[:half]) / half
        later = sum(daily[half:]) / (len(daily) - half)
        growths.append(later / earlier if earlier else 1.0)
        feat = features(game)
        if feat is not None:
            slopes.append(feat["slope"])
    if not growths:
        return "normal"
    drift, slope = median(growths), median(slopes)
    if drift < 0.89 and slope < -0.018:
        return "none"
    if drift >= 1.12:
        return "viral"
    if drift >= 0.98:
        return "normal"
    return "quiet"


def projected_gain(feat):
    """Visits expected over the next 30 days at the damped rate."""
    shrink = min(1.0, feat["live_days"] / SHRINK_DAYS)
    rate = min(feat["slope"] * DAMPING * shrink, RATE_CAP)
    if rate <= 1e-9:
        return feat["level"] * 30.0
    step = math.exp(rate)
    return feat["level"] * step * (math.exp(30 * rate) - 1.0) / (step - 1.0)


def rank(snapshot):
    games = snapshot.get("games", [])
    kind = week_kind(games)
    if kind == "none":
        return []
    scored = []
    for game in games:
        if game.get("visits", 0) >= 25000 or not game.get("id"):
            continue
        feat = features(game)
        if feat is None:
            continue
        staying = (1.0
                   + FAV_WEIGHT * max(0.0, feat["fav_share"] - 0.04)
                   + SESS_WEIGHT * max(0.0, feat["session"] - 10.0) / 20.0)
        base = projected_gain(feat) * staying / feat["need"]
        trusted = (feat["age"] < MAX_AGE
                   and feat["slope"] >= MIN_SLOPE
                   and feat["resid_sd"] <= MAX_RESID
                   and feat["rises"] >= MIN_UPS
                   and feat["spike_share"] <= MAX_SPIKE)
        score = base if trusted else base * FALLBACK_PENALTY
        scored.append((score, trusted, game["id"]))
    # Trusted growers first, best score first; untrusted games only fill
    # spare viral-week slots, where a wrong tail pick costs nothing.
    scored.sort(key=lambda row: (0 if row[1] else 1, -row[0]))
    # A repeated id would fail the whole test, so picks are de-duplicated
    # in rank order even though snapshot ids are meant to be unique.
    seen, ordered = set(), []
    for score, trusted, game_id in scored:
        if game_id not in seen:
            seen.add(game_id)
            ordered.append((score, trusted, game_id))
    if kind == "viral":
        return [game_id for _, _, game_id in ordered[:10]]
    picks = [game_id for score, trusted, game_id in ordered
             if trusted and score >= PICK_BAR]
    return picks[:PICK_LIMITS[kind]]


def main():
    input_path = output_path = None
    if os.path.isdir("/input"):
        names = sorted(name for name in os.listdir("/input")
                       if name.endswith(".in"))
        if names:
            input_path = os.path.join("/input", names[0])
            output_path = os.path.join("/output", names[0][:-3] + ".out")
    if input_path:
        # utf-8-sig so a leading byte-order mark cannot break the parse.
        with open(input_path, "r", encoding="utf-8-sig") as handle:
            snapshot = json.load(handle)
    else:
        snapshot = json.load(sys.stdin)
    text = json.dumps({"ranked": rank(snapshot)})
    if output_path:
        os.makedirs("/output", exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
    sys.stdout.write(text + "\n")


if __name__ == "__main__":
    main()
