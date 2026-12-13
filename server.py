#!/usr/bin/env python3
"""Meteora LP Risk Planner - Day 1 skeleton.

Read-only CoinGecko proxy. No wallet, no transactions, no profit claims.
The API key stays server-side in COINGECKO_API_KEY (see .env.example);
it is never sent to the browser and must never be committed.
"""
import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).parent
STATIC = ROOT / "static"
API_BASE = "https://pro-api.coingecko.com"
DEXES = "meteora,meteora-damm-v2,meteora-dlmm-pro"
ADDRESS_RE = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")


def load_dotenv():
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


def fetch_coingecko(path):
    """One read-only GET. Returns (status, payload-with-provenance)."""
    key = os.environ.get("COINGECKO_API_KEY", "").strip()
    fetched_at = datetime.now(timezone.utc).isoformat()
    if not key:
        return 503, {
            "error": "COINGECKO_API_KEY is not set. Copy .env.example to .env and add your own key.",
            "source": f"CoinGecko {path}",
            "fetched_at": fetched_at,
        }
    request = urllib.request.Request(
        API_BASE + path,
        headers={"x-cg-pro-api-key": key, "accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, {
            "error": f"CoinGecko returned HTTP {exc.code}. No data was invented to fill this gap.",
            "source": f"CoinGecko {path}",
            "fetched_at": fetched_at,
        }
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        return 502, {
            "error": f"Could not read CoinGecko ({type(exc).__name__}). No data was invented to fill this gap.",
            "source": f"CoinGecko {path}",
            "fetched_at": fetched_at,
        }
    return 200, {"source": f"CoinGecko {path}", "fetched_at": fetched_at, "data": payload}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC), **kwargs)

    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/pools":
            status, payload = fetch_coingecko(
                "/api/v3/onchain/pools/megafilter?page=1&networks=solana"
                f"&dexes={DEXES}&include=base_token,quote_token,dex"
            )
            return self.send_json(status, payload)
        match = re.fullmatch(r"/api/pool/([^/]+)(/ohlcv)?", path)
        if match:
            address = match.group(1)
            if not ADDRESS_RE.match(address):
                return self.send_json(400, {"error": "Invalid Solana pool address."})
            if match.group(2):
                upstream = (
                    f"/api/v3/onchain/networks/solana/pools/{address}"
                    "/ohlcv/day?aggregate=1&limit=7"
                )
            else:
                upstream = (
                    f"/api/v3/onchain/networks/solana/pools/{address}"
                    "?include=base_token,quote_token,dex"
                )
            status, payload = fetch_coingecko(upstream)
            return self.send_json(status, payload)
        if path.startswith("/api/"):
            return self.send_json(404, {"error": "Unknown API route."})
        return super().do_GET()

    def log_message(self, fmt, *args):  # keep logs free of query strings
        print(f"{self.command} {urlparse(self.path).path}")


if __name__ == "__main__":
    load_dotenv()
    port = int(os.environ.get("PORT", "8000"))
    print(f"Meteora LP Risk Planner on http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
