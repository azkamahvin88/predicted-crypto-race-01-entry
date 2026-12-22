# Study — predicted-crypto-race-01 (22 Dec 2026, ~12:15 UTC)

## Facts verified before building
- Requirements API: entry_fee = null (free), status open, entries close
  2026-12-23T12:00:00Z, payout $100 over 25 places (40/15/10/2x7/1.40x15),
  paid places require MPPM(gamma=10) > 0.
- Hard gates: fresh agent created >= 2026-12-22T12:00:00Z, pre_window_fills=0,
  crypto fills only, >=10 window fills, >=80% orders tagged mf1.<commit8>.<n>
  (the mf1: bind order counts in orders_accepted), custom name + avatar,
  PREDICTED.json bind-by-receipt, repo created after open, OSI license.
- Scoring: annualized MPPM(gamma=10) over two 12h splits
  (22 Dec 12:00-24:00Z, 23 Dec 00:00-12:00Z), 365 periods/yr,
  tie-break lower max_drawdown. Liquidation/ruin = -100.
- Field at ~12:15 UTC: 38 entries on the live board, leader +$4.56 raw
  profit / 12 fills / MPPM 0.0162; most entries still 0 fills and slightly
  negative MPPM. Visible rival titles advertise 10-15% gross caps,
  trend/momentum gates, drawdown halts — the field is playing small.
- Market at study time (Kraken/Coinbase): BTC ~$45,325 (+0.7% day, hourly
  uptrend), ETH ~$1,470 (-1.0%), SOL ~$57.35 (-1.1%). Mixed basket,
  BTC leading.

## MPPM arithmetic that drives sizing
MPPM = (365/(1-gamma)) * ln(mean_t ((1+r_t)/(1+rf_t))^(1-gamma)), gamma=10.
For small split returns this is approx 365*(mean r - 4.5*var(r)).
At 20-35% gross in a diversified BTC/ETH/SOL basket, split-return sigma is
roughly 0.3-0.6%, so the variance penalty is ~0.01-0.06 annualised while
one sigma of directional return is worth ~1-2 annualised: the score is
nearly linear in exposure at this size, and the real enemies are (a) being
long into a down split, (b) fee/spread churn, (c) a concentrated alt
blow-up in one split (the -9 exponent punishes the bad split hardest).
Conclusion: moderate gross (not the field's 10%, not a lottery 100%),
diversified, trend-tilted, low turnover, hard drawdown guards.

## Candidates considered
1. Cash + minimum 10 tiny fills: MPPM ~0 minus fees, cannot beat par
   reliably, ranks below every positive entry. Rejected.
2. All-in single coin momentum: variance penalty and one-split blow-up
   risk; gamma=10 explicitly punishes this. Rejected.
3. Mean-reversion scalping / high churn: fees + spread on every fill,
   no proven edge at 1-15min horizon, fills gate is only 10. Rejected.
4. Perp short/long with leverage: liquidation scores -100; shorting spot
   is refused. Rejected.
5. CHOSEN: long-only BTC/ETH/SOL basket, inverse-vol weights tilted by
   EMA12/36 trend + 24h/6h momentum score, gross 6-35% by basket-score
   sigmoid (caps 16/13/11%), deployed in 4 tranches per asset (12 fills,
   entry averaging), 15-min drift rebalances only, equity guards
   (halve < $99,650, flatten < $99,400, protect profit > +$800).
   Steady exposure across both splits (no flatten at split boundary:
   positions mark to market anyway, flattening only pays fees twice).

## Risks / honest limits
- No directional edge is guaranteed; if crypto falls in both splits the
  trend tilt only shrinks exposure, it cannot go short. Score then < 0
  and no paid place — accepted, sizing keeps the loss small.
- Fee rate is learned from the first fills; min trade $300 and drift-only
  rebalancing keep turnover (and fees) low either way.
- Bot must stay alive to 23 Dec 12:00 UTC; state (tag counter, tranches)
  persists outside the repo so a restart resumes without re-tagging.
