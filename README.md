[![Undervisited Radar](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/huttey/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/huttey/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

# Undervisited Radar

A small offline program (`main.py`, Python 3.13, stdlib only) that reads one
JSON snapshot of Roblox game records from `/input/<id>.in` and writes a
ranked shortlist of game ids to `/output/<id>.out`.

It ranks games by likelihood of passing 100,000 total visits within 30 days,
keeping only games under 25,000 visits. The forecaster separates sustained
growth from single spikes: it fits a log-linear trend to each game's 14 daily
visit counts and trusts only smooth growers (low residual noise around the
trend, growth spread over days, no one-day spike), projects 30 days of growth
at a damped rate, and requires the projection to plausibly reach the 100k bar.
Staying power (favorites share, session length) nudges the score. The week
type is read from the platform drift of established games: on a week where
nothing can break out it answers with an empty list, and it stays selective
(3 picks on quiet weeks, 6 on normal, 10 on viral) because extra weak picks
dilute the score.

Fitted and validated on the kit's 12 practice snapshots: 12/12 passed at the
0.4 bar, mean score 0.77.

Referral: https://make.fun/r/rsq9xkyh
