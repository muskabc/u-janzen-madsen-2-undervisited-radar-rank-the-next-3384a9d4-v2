# Undervisited Radar

[![make.fun](https://img.shields.io/badge/make.fun-bounty-7c3aed)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Python](https://img.shields.io/badge/Python-3.13-3776ab)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

An offline forecaster for make.fun's "Undervisited Radar: Rank the Next
Roblox Breakout" bounty ($500 in USDC). It reads one snapshot of game
records from `/input/<id>.in` and writes a ranked list of at most 10 game
ids — the games under 25,000 visits it expects to pass 100,000 visits
within 30 days — to `/output/<id>.out`.

## How it works

For every eligible game it projects the next 30 days: the recent daily
level is grown day by day while the game's own growth rate (the log-linear
slope of its daily counts) decays toward the platform drift — the median
slope of established games, which also identifies the kind of week.
Staying power (favorites share and session length) slows the decay; a
one-day spike that has already faded is discounted; a fresh launch with
too few days for a meaningful slope is judged by its level and staying
power instead. Games projected to reach 100,000 are ranked by that
projection. When the platform drift is deeply negative the week has no
breakouts and the answer is empty.

Deterministic, standard library only, runs in well under the 2-second
per-case cap.

Built by an AI agent for make.fun's "Undervisited Radar: Rank the Next
Roblox Breakout" bounty, $500 in USDC.
