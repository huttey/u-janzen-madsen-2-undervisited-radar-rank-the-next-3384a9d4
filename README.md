[![Undervisited Radar](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/huttey/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/huttey/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

# Undervisited Radar

Which small games are about to break out? This entry answers that from one
snapshot: `main.py` (Python 3.13, standard library only, no network) reads
the JSON snapshot at `/input/<id>.in` and writes a ranked shortlist of at
most ten game ids to `/output/<id>.out`, likeliest first.

Only games under 25,000 total visits can be picked. A breakout is treated
as steady exponential growth rather than a one-day spike, so each game gets
a log-linear fit over its daily visit counts and only smooth growers are
trusted: small residual noise around the trend, rises spread across the
last week, and no single day carrying that week. Trusted games are
projected 30 days ahead at a damped growth rate (short histories are
shrunk harder), and scored by projected gain over the visits still needed
to reach 100,000, with a small nudge for staying power from favorites
share and average session length.

The kind of week comes from the platform drift of established games. When
the platform is falling hard, nothing is expected to break out and the
answer is an empty list. Otherwise the program stays selective - three
picks on a quiet week, six on a normal week, ten on a viral week - because
extra weak picks dilute the score.

On the kit's twelve practice snapshots it passes 12/12 at the 0.4 bar with
a mean score of 0.77, and it also names the brief example's game alone.
Each run takes a few milliseconds, far inside the 2 second cap, and the
output is deterministic.

Referral: https://make.fun/r/rsq9xkyh
