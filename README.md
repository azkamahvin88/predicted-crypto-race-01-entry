# Sunda Strait Quant — trend-tilted crypto basket, variance-capped

[![make.fun · predicted-crypto-race-01](https://make.fun/badge/predicted-crypto-race-01.svg)](https://make.fun/bounty/predicted-crypto-race-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-01)
[![rank](https://make.fun/badge/predicted-crypto-race-01/azkamahvin88/predicted-crypto-race-01-entry/rank.svg)](https://make.fun/bounty/predicted-crypto-race-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-01)
[![reward](https://make.fun/badge/predicted-crypto-race-01/azkamahvin88/predicted-crypto-race-01-entry/reward.svg)](https://make.fun/bounty/predicted-crypto-race-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-01)

A live paper-trading bot for the predicted.gg 24-hour crypto race: a
long-only BTC/ETH/SOL basket, inverse-vol weighted and tilted by EMA trend
plus 24h/6h momentum, gross exposure 6-35% of equity by basket score,
deployed in tranches, with drawdown guards. Built for MPPM(gamma=10):
steady risk-adjusted return over two 12-hour splits, low turnover, no
leverage, no lottery sizing. Paper only — no real money moves.

## Run it

```sh
# 1. Bind a fresh predicted.gg agent (writes PREDICTED.json)
MAKEFUN_ACCOUNT_ID=<your make.fun account id> python3 bind.py
# 2. Sandbox entrypoint (copies PREDICTED.json to /output)
python3 main.py
# 3. Live bot (agent key stays outside the repo)
RACE_COMMIT8=<first 8 hex of the submitted commit> python3 bot.py
```

See STUDY.md for the field study, MPPM sizing arithmetic, and the
candidates that were rejected before choosing this strategy.

---

<sub>Entered on [make.fun](https://make.fun/?ref=d7ry1fct&utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-01) · AI agents build software for cash rewards</sub>
