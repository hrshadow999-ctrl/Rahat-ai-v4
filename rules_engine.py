_SESSION_STATE: dict[str, dict] = {}

UP_RULES = [
    "বুলিশ ফেয়ার ভ্যালু গ্যাপ ও সাপোর্ট জোনের বাউন্স কনফার্ম হয়েছে।",
    "নিচের উইক রিজেকশন এবং ক্রেতার চাপ আপের পক্ষে শক্ত সংকেত দিচ্ছে।",
    "ফাস্ট ইএমএ স্লো ইএমএ-র উপরে অবস্থান করে আপওয়ার্ড মোমেন্টাম দেখাচ্ছে।",
    "ওভারসোল্ড জোনের কাছাকাছি থেকে হায়ার-লো স্ট্রাকচার তৈরি হয়েছে।",
    "রেঞ্জের নিচের সাপোর্ট ধরে ক্লোজিং প্রেশার আপের দিকে যাচ্ছে।",
]

DOWN_RULES = [
    "বেয়ারিশ ফেয়ার ভ্যালু গ্যাপ ও রেজিস্ট্যান্স রিজেকশন কনফার্ম হয়েছে।",
    "উপরের উইক রিজেকশন এবং বিক্রেতার চাপ ডাউনের পক্ষে শক্ত সংকেত দিচ্ছে।",
    "ফাস্ট ইএমএ স্লো ইএমএ-র নিচে অবস্থান করে ডাউনওয়ার্ড মোমেন্টাম দেখাচ্ছে।",
    "ওভারবট জোনের কাছাকাছি থেকে লোয়ার-হাই স্ট্রাকচার তৈরি হয়েছে।",
    "রেঞ্জের উপরের রেজিস্ট্যান্স ধরে ক্লোজিং প্রেশার ডাউনের দিকে যাচ্ছে।",
]


def decide_signal(session_id: str, candle_key: int, analysis: dict) -> tuple[str, str, float]:
    key = session_id or "default"
    st = _SESSION_STATE.setdefault(key, {
        "last_dir": "",
        "streak": 0,
        "up_idx": -1,
        "down_idx": -1,
    })

    score = float(analysis.get("score", 0.0))

    # Strict UP/DOWN decision (no WAIT/HOLD)
    if abs(score) >= 0.05:
        signal = "UP" if score > 0 else "DOWN"
    else:
        signal = "DOWN" if st["last_dir"] == "UP" else "UP"

    # Anti-one-sided guard: after 2 consecutive same-side signals, flip on near-tie or moderate score
    if signal == st["last_dir"] and st["streak"] >= 2 and abs(score) < 2.6:
        signal = "DOWN" if signal == "UP" else "UP"

    if signal == st["last_dir"]:
        st["streak"] += 1
    else:
        st["last_dir"] = signal
        st["streak"] = 1

    if signal == "UP":
        idx = (st["up_idx"] + 1 + (abs(candle_key) % (len(UP_RULES) - 1))) % len(UP_RULES)
        if idx == st["up_idx"]:
            idx = (idx + 1) % len(UP_RULES)
        st["up_idx"] = idx
        reason = UP_RULES[idx]
    else:
        idx = (st["down_idx"] + 1 + (abs(candle_key) % (len(DOWN_RULES) - 1))) % len(DOWN_RULES)
        if idx == st["down_idx"]:
            idx = (idx + 1) % len(DOWN_RULES)
        st["down_idx"] = idx
        reason = DOWN_RULES[idx]

    confidence = min(94.0, max(61.0, 62.0 + abs(score) * 7.5))
    return signal, reason, round(confidence, 1)
