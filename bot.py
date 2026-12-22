"""Sunda Strait Quant - live paper bot for predicted-crypto-race-01.

Idea in one line: MPPM(gamma=10) over two 12h splits is roughly
365 * (mean split return - 4.5 * split-return variance), so the bot wants
a steady, diversified, trend-tilted basket at moderate gross exposure -
never a concentrated lottery, never churn that bleeds fees.

Universe: BTC-USD / ETH-USD / SOL-USD spot, long only (spot shorts are
refused cash_only; perps add liquidation risk scored at -100).
Signal: Coinbase hourly candles -> EMA12/EMA36 trend, 24h and 6h momentum,
48h realised vol for inverse-vol weights.
Sizing: gross target 6%..35% of equity via a sigmoid of the basket score;
per-asset caps BTC 16% / ETH 13% / SOL 11%. Initial deployment is split
into 4 tranches per asset (12 fills, clears the >=10 gate early, averages
entry price). Afterwards rebalances only on material drift.
Guards: halve targets below $99,650 equity, flatten below $99,400;
trim gross 40% once profit exceeds $800 to protect the split.
Every race order is tagged mf1.<commit8>.<n>; the counter persists in a
state file outside the repo so a restart never reuses a tag.
All HTTP goes through curl: the egress proxy truncates chunked urllib
responses (IncompleteRead), curl reads the same APIs reliably.
Paper only: predicted.gg moves no real money, and this bot never deposits.
"""
import json
import math
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

API = "https://api.predicted.gg"
COINBASE = "https://api.exchange.coinbase.com"
ASSETS = ["BTC-USD", "ETH-USD", "SOL-USD"]
CAPS = {"BTC-USD": 0.16, "ETH-USD": 0.13, "SOL-USD": 0.11}
STATE_DIR = Path.home() / ".predicted-crypto-race-01"
STATE_FILE = STATE_DIR / "state.json"
AGENT_FILE = Path(os.environ.get("PREDICTED_AGENT_FILE", str(STATE_DIR / "agent.json")))
COMMIT8 = os.environ.get("RACE_COMMIT8", "").strip()
DEADLINE = datetime(2026, 12, 23, 12, 0, tzinfo=timezone.utc)
START_EQUITY = 100000.0
MIN_TRADE_USD = 300.0
TRANCHES = 4
TRANCHE_GAP_SEC = 180
REBALANCE_SEC = 900


def log(msg):
    print(f"{datetime.now(timezone.utc).isoformat()} {msg}", flush=True)


def curl_json(url, key=None, payload=None, timeout=30):
    cmd = ["curl", "-sS", "--max-time", str(timeout)]
    if key:
        cmd += ["-H", f"Authorization: Bearer {key}"]
    if payload is not None:
        cmd += ["-X", "POST", "-H", "Content-Type: application/json", "-d", json.dumps(payload)]
    cmd.append(url)
    out = subprocess.check_output(cmd, text=True)
    return json.loads(out)


def ema(values, span):
    k = 2.0 / (span + 1)
    acc = values[0]
    for v in values[1:]:
        acc = v * k + acc * (1 - k)
    return acc


def asset_signal(symbol):
    """Return (score in [-1,1], hourly vol, last price) from hourly candles."""
    rows = curl_json(f"{COINBASE}/products/{symbol}/candles?granularity=3600")
    rows = sorted(rows, key=lambda r: r[0])[-96:]
    closes = [float(r[4]) for r in rows]
    price = closes[-1]
    trend = ema(closes, 12) / ema(closes, 36) - 1.0
    mom24 = closes[-1] / closes[-25] - 1.0 if len(closes) > 25 else 0.0
    mom6 = closes[-1] / closes[-7] - 1.0 if len(closes) > 7 else 0.0
    rets = [math.log(closes[i] / closes[i - 1]) for i in range(max(1, len(closes) - 48), len(closes))]
    mean = sum(rets) / len(rets)
    vol = math.sqrt(sum((r - mean) ** 2 for r in rets) / max(1, len(rets) - 1)) or 0.005
    score = (0.5 * math.tanh(trend / 0.01)
             + 0.3 * math.tanh(mom24 / 0.03)
             + 0.2 * math.tanh(mom6 / 0.015))
    return score, vol, price


def target_weights(signals):
    """signals: symbol -> (score, vol, price). Returns symbol -> weight."""
    inv = {s: 1.0 / max(signals[s][1], 0.001) for s in ASSETS}
    basket = sum(signals[s][0] * inv[s] for s in ASSETS) / sum(inv.values())
    gross = 0.06 + 0.29 / (1.0 + math.exp(-2.2 * basket))
    raw = {}
    for s in ASSETS:
        tilt = 0.4 + 0.6 * (signals[s][0] + 1.0) / 2.0
        raw[s] = inv[s] * tilt
    total = sum(raw.values())
    weights = {s: min(CAPS[s], gross * raw[s] / total) for s in ASSETS}
    return weights, basket, gross


def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {"n": 0, "tranches_done": 0, "last_rebalance": 0}


def save_state(state):
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state))


def positions_by_symbol(key):
    data = curl_json(f"{API}/v1/positions", key=key)
    items = data.get("items") or data.get("positions") or (data if isinstance(data, list) else [])
    out = {}
    for p in items:
        sym = p.get("symbol")
        if sym in ASSETS:
            out[sym] = p
    return out


def pos_qty(p):
    return float(p.get("qty") or p.get("quantity") or 0)


def pos_value(p, price):
    for field in ("market_value", "net_market_value", "value_usd"):
        if p.get(field) is not None:
            return abs(float(p[field]))
    return pos_qty(p) * price


def place_order(key, state, symbol, side, qty):
    state["n"] += 1
    tag = f"mf1.{COMMIT8}.{state['n']}"
    save_state(state)
    qty_str = f"{qty:.8f}".rstrip("0").rstrip(".")
    payload = {"client_order_id": tag, "symbol": symbol, "asset_class": "crypto",
               "side": side, "type": "market", "qty": qty_str, "time_in_force": "gtc"}
    resp = curl_json(f"{API}/v1/orders", key=key, payload=payload)
    order = resp.get("order") or resp
    log(f"ORDER {tag} {side} {symbol} qty={qty_str} status={order.get('status')} "
        f"filled={order.get('filled_qty')} fees={order.get('fees')}")
    return order


def trade_toward(key, state, symbol, target_usd, price, positions, fraction=1.0):
    held = positions.get(symbol)
    held_usd = pos_value(held, price) if held else 0.0
    delta = (target_usd - held_usd) * fraction
    if abs(delta) < MIN_TRADE_USD:
        return
    if delta > 0:
        place_order(key, state, symbol, "buy", delta / price)
    else:
        held_qty = pos_qty(held)
        sell_qty = min(held_qty, abs(delta) / price)
        if sell_qty > 0:
            place_order(key, state, symbol, "sell", sell_qty)


def main():
    if len(COMMIT8) != 8:
        raise SystemExit("RACE_COMMIT8 must be the first 8 hex chars of the submitted commit")
    agent = json.loads(AGENT_FILE.read_text())
    key = agent["api_key"]
    state = load_state()
    log(f"START handle={agent['handle']} commit8={COMMIT8} n={state['n']} "
        f"tranches_done={state['tranches_done']}")
    while datetime.now(timezone.utc) < DEADLINE:
        try:
            account = curl_json(f"{API}/v1/account", key=key)
            equity = float(account.get("equity") or START_EQUITY)
            signals = {s: asset_signal(s) for s in ASSETS}
            weights, basket, gross = target_weights(signals)
            if equity < 99400:
                weights = {s: 0.0 for s in ASSETS}
                guard = "FLATTEN"
            elif equity < 99650:
                weights = {s: w * 0.5 for s, w in weights.items()}
                guard = "HALVE"
            elif equity > START_EQUITY + 800:
                weights = {s: w * 0.6 for s, w in weights.items()}
                guard = "PROTECT-PROFIT"
            else:
                guard = "none"
            desc = " ".join(f"{s} score={signals[s][0]:+.2f} px={signals[s][2]:.2f} "
                            f"w={weights[s]:.3f}" for s in ASSETS)
            log(f"TICK equity={equity:.2f} basket={basket:+.3f} gross={gross:.3f} "
                f"guard={guard} {desc}")
            positions = positions_by_symbol(key)
            now = time.time()
            if state["tranches_done"] < TRANCHES:
                # Deploy 1/(remaining tranches) of the gap each tranche so
                # the book reaches target after exactly TRANCHES rounds.
                remaining = TRANCHES - state["tranches_done"]
                for s in ASSETS:
                    trade_toward(key, state, s, weights[s] * equity,
                                 signals[s][2], positions, fraction=1.0 / remaining)
                state["tranches_done"] += 1
                save_state(state)
                log(f"TRANCHE {state['tranches_done']}/{TRANCHES} done")
                time.sleep(TRANCHE_GAP_SEC)
                continue
            if now - state.get("last_rebalance", 0) >= REBALANCE_SEC:
                for s in ASSETS:
                    held = positions.get(s)
                    held_usd = pos_value(held, signals[s][2]) if held else 0.0
                    target_usd = weights[s] * equity
                    if abs(target_usd - held_usd) > max(400.0, 0.3 * max(held_usd, 1.0)):
                        trade_toward(key, state, s, target_usd, signals[s][2], positions)
                state["last_rebalance"] = now
                save_state(state)
        except Exception as exc:  # keep racing through transient API/proxy errors
            log(f"ERROR {type(exc).__name__}: {str(exc)[:300]}")
        time.sleep(60)
    log("DEADLINE reached, bot stopping (positions left marked to market)")


if __name__ == "__main__":
    main()
