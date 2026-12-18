import os

SYMBOLS_DEFAULT = "BTCUSDT"
TIMEFRAME_DEFAULT = "1M"
HTTP_TIMEOUT_SEC = float(os.getenv("HTTP_TIMEOUT_SEC", "6.0"))
CACHE_TTL_SEC = float(os.getenv("CACHE_TTL_SEC", "8.0"))
API_KEY = os.getenv("SIGNAL_API_KEY", "")
