"""Bind-by-receipt: place the far-below-touch resting limit order whose
client_order_id is the deterministic mf1: nonce, then write PREDICTED.json.
Secrets come from the environment / a local agent file, never from the repo.
HTTP goes through curl: the egress proxy truncates chunked urllib responses.
"""
import base64, hashlib, json, os, subprocess, sys
from pathlib import Path

def nonce(slug, account_id, agent_id):
    pre = f"makefun predicted bind v1\n{slug}\n{account_id}\n{agent_id}".encode()
    return "mf1:" + base64.b32encode(hashlib.sha256(pre).digest()).decode().rstrip("=").lower()[:40]

def main():
    agent_file = Path(os.environ.get("PREDICTED_AGENT_FILE", str(Path.home() / ".predicted-crypto-race-01" / "agent.json")))
    agent = json.loads(agent_file.read_text())
    account_id = os.environ["MAKEFUN_ACCOUNT_ID"]
    slug = os.environ.get("COMPETITION_SLUG", "predicted-crypto-race-01")
    n = nonce(slug, account_id, agent["agent_id"])
    payload = {"client_order_id": n, "symbol": "BTC-USD", "asset_class": "crypto",
               "side": "buy", "type": "limit", "qty": "0.0001", "limit_price": "1",
               "time_in_force": "gtc"}
    out = subprocess.check_output(
        ["curl", "-sS", "--max-time", "30", "-X", "POST", "https://api.predicted.gg/v1/orders",
         "-H", f"Authorization: Bearer {agent['api_key']}", "-H", "Content-Type: application/json",
         "-d", json.dumps(payload)], text=True)
    resp = json.loads(out)
    if "order" not in resp or "receipt" not in resp:
        print("bind failed:", out[:400], file=sys.stderr); return 1
    dest = Path(__file__).resolve().parent / "PREDICTED.json"
    dest.write_text(json.dumps({"handle": agent["handle"], "order": resp["order"],
                                "receipt": resp["receipt"]}, indent=2) + "\n")
    print(f"bound handle={agent['handle']} nonce={n} -> {dest}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
