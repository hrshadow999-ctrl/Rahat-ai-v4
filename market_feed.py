import time
import httpx
from config import CACHE_TTL_SEC, HTTP_TIMEOUT_SEC

_CACHE: dict[str, tuple[float, list[dict]]] = {}


def _normalize_symbol(pair: str) -> str:
    s = (pair or "BTCUSDT").upper().replace("/", "").replace("-", "").strip()
    if s == "BTCUSD":
        return "BTCUSDT"
    return s


async def fetch_klines(pair: str = "BTCUSDT", limit: int = 40, hint: dict | None = None) -> list[dict]:
    sym = _normalize_symbol(pair)
    now = time.time()
    cached = _CACHE.get(sym)
    if cached and (now - cached[0]) < CACHE_TTL_SEC:
        return cached[1]

    endpoints = [
        f"https://api.binance.com/api/v3/klines?symbol={sym}&interval=1m&limit={limit}",
        f"https://api.binance.us/api/v3/klines?symbol={sym}&interval=1m&limit={limit}",
    ]

    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SEC) as client:
        for url in endpoints:
            try:
                resp = await client.get(url)
                if resp.status_code == 200:
                    raw = resp.json()
                    candles = []
                    for row in raw:
                        candles.append({
                            "open": float(row[1]),
                            "high": float(row[2]),
                            "low": float(row[3]),
                            "close": float(row[4]),
                            "volume": float(row[5]),
                        })
                    if len(candles) >= 10:
                        _CACHE[sym] = (now, candles)
                        return candles
            except Exception:
                continue

    # Fallback synthetic series from Android screenHint if exchange API is blocked/unreachable
    h = hint or {}
    cur_y = float(h.get("curY") or 500.0)
    delta_y = float(h.get("deltaY") or 0.0)
    candles = []
    base = max(10.0, 2000.0 - cur_y)
    step = -delta_y * 0.25
    for i in range(limit):
        o = base + (i - limit) * step
        c = o + (step * 0.8 if i % 2 == 0 else -step * 0.4)
        hi = max(o, c) + abs(step) * 0.6 + 1.0
        lo = min(o, c) - abs(step) * 0.6 - 1.0
        candles.append({"open": o, "high": hi, "low": lo, "close": c, "volume": 100.0})
    return candles
