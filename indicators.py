def calc_ema(values: list[float], period: int) -> float:
    if not values:
        return 0.0
    k = 2.0 / (period + 1.0)
    ema = values[0]
    for v in values[1:]:
        ema = v * k + ema * (1.0 - k)
    return ema


def calc_rsi(closes: list[float], period: int = 14) -> float:
    if len(closes) <= period:
        return 50.0
    gains = 0.0
    losses = 0.0
    for i in range(len(closes) - period, len(closes)):
        diff = closes[i] - closes[i - 1]
        if diff >= 0:
            gains += diff
        else:
            losses += abs(diff)
    if losses == 0:
        return 75.0
    rs = gains / losses
    return 100.0 - (100.0 / (1.0 + rs))


def detect_fvg_bias(candles: list[dict]) -> float:
    if len(candles) < 4:
        return 0.0
    c1, c3 = candles[-3], candles[-1]
    score = 0.0
    if c3["low"] > c1["high"]:
        score += 1.2  # Bullish FVG
    if c3["high"] < c1["low"]:
        score -= 1.2  # Bearish FVG
    return score


def analyze_candles(candles: list[dict], hint: dict | None = None) -> dict:
    closes = [c["close"] for c in candles]
    last = candles[-1]
    prev = candles[-2] if len(candles) >= 2 else last

    ema_fast = calc_ema(closes[-20:], 7)
    ema_slow = calc_ema(closes[-30:], 21)
    rsi = calc_rsi(closes, 14)
    fvg_score = detect_fvg_bias(candles)

    body = abs(last["close"] - last["open"])
    upper_wick = last["high"] - max(last["open"], last["close"])
    lower_wick = min(last["open"], last["close"]) - last["low"]

    recent_highs = max(c["high"] for c in candles[-15:])
    recent_lows = min(c["low"] for c in candles[-15:])
    span = max(1e-9, recent_highs - recent_lows)
    pos_in_range = (last["close"] - recent_lows) / span

    score = 0.0
    tags = []

    if ema_fast >= ema_slow:
        score += 1.5
        tags.append("ema_up")
    else:
        score -= 1.5
        tags.append("ema_down")

    if rsi < 38:
        score += 1.2
        tags.append("rsi_oversold")
    elif rsi > 62:
        score -= 1.2
        tags.append("rsi_overbought")

    if fvg_score > 0:
        score += fvg_score
        tags.append("fvg_bull")
    elif fvg_score < 0:
        score += fvg_score
        tags.append("fvg_bear")

    if lower_wick > max(body, upper_wick) * 1.25:
        score += 1.1
        tags.append("lower_wick_rej")
    if upper_wick > max(body, lower_wick) * 1.25:
        score -= 1.1
        tags.append("upper_wick_rej")

    if pos_in_range <= 0.30:
        score += 1.0
        tags.append("support_bounce")
    elif pos_in_range >= 0.70:
        score -= 1.0
        tags.append("resistance_rej")

    # Blend subtle screenHint if available
    h = hint or {}
    delta_y = float(h.get("deltaY") or 0.0)
    if delta_y < -1.0:
        score += 0.6
    elif delta_y > 1.0:
        score -= 0.6

    return {
        "score": score,
        "rsi": round(rsi, 2),
        "pos_in_range": round(pos_in_range, 3),
        "tags": tags,
        "prev_close": prev["close"],
        "last_close": last["close"],
    }
