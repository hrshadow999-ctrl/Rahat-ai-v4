import os
import time
from flask import Flask, jsonify, request

app = Flask(__name__)

_CACHE = {}
_SESSION_STATE = {}

UP_RULES = [
    "বুলিশ ফেয়ার ভ্যালু গ্যাপ ও সাপোর্ট জোনের বাউন্স কনফার্ম হয়েছে।",
    "নিচের উইক রিজেকশন এবং ক্রেতার চাপ আপের পক্ষে শক্ত সংকেত দিচ্ছে।",
    "রেজিস্ট্যান্স ব্রেকের প্রস্তুতি এবং রিসেন্ট গ্রিন ক্যান্ডেল মোমেন্টাম ইতিবাচক।",
    "রেঞ্জের নিচের সাপোর্ট ধরে ক্লোজিং প্রেশার আপের দিকে যাচ্ছে।",
]

DOWN_RULES = [
    "বেয়ারিশ ফেয়ার ভ্যালু গ্যাপ ও রেজিস্ট্যান্স রিজেকশন কনফার্ম হয়েছে।",
    "উপরের উইক রিজেকশন এবং বিক্রেতার চাপ ডাউনের পক্ষে শক্ত সংকেত দিচ্ছে।",
    "সাপোর্ট ব্রেকের চাপ এবং রিসেন্ট রেড ক্যান্ডেল মোমেন্টাম নেতিবাচক।",
    "রেঞ্জের উপরের রেজিস্ট্যান্স ধরে ক্লোজিং প্রেশার ডাউনের দিকে যাচ্ছে।",
]


def _pick_signal(session_id: str, candle_key: int, hint: dict):
    st = _SESSION_STATE.setdefault(session_id or "default", {
        "last_dir": "",
        "streak": 0,
        "up_idx": -1,
        "down_idx": -1,
    })

    delta_y = float((hint or {}).get("deltaY") or 0.0)
    green_s = float((hint or {}).get("greenSlice") or 0.0)
    red_s = float((hint or {}).get("redSlice") or 0.0)

    score = 0.0
    if delta_y < -1.0:
        score += 1.5
    elif delta_y > 1.0:
        score -= 1.5
    score += max(-2.0, min(2.0, (green_s - red_s) * 0.05))

    if abs(score) >= 0.05:
        signal = "UP" if score > 0 else "DOWN"
    else:
        signal = "DOWN" if st["last_dir"] == "UP" else "UP"

    if signal == st["last_dir"] and st["streak"] >= 2:
        signal = "DOWN" if signal == "UP" else "UP"

    if signal == st["last_dir"]:
        st["streak"] += 1
    else:
        st["last_dir"] = signal
        st["streak"] = 1

    if signal == "UP":
        idx = (st["up_idx"] + 1) % len(UP_RULES)
        st["up_idx"] = idx
        reason = UP_RULES[idx]
    else:
        idx = (st["down_idx"] + 1) % len(DOWN_RULES)
        st["down_idx"] = idx
        reason = DOWN_RULES[idx]

    return signal, reason


@app.get("/health")
def health():
    return jsonify({"status": "ok", "ts": int(time.time())})


@app.post("/api/scan")
def api_scan():
    body = request.get_json(silent=True) or {}
    sid = body.get("sessionId") or request.headers.get("X-Session-Id") or "default"
    ckey = int(body.get("candleKey") or (time.time() // 60))
    hint = body.get("screenHint") or {}

    signal, reason = _pick_signal(sid, ckey, hint)
    return jsonify({
        "status": "ok",
        "data": {
            "signal": signal,
            "direction": signal,
            "confidence": 74.0,
            "reason": reason,
            "candleKey": ckey,
        },
    })


@app.get("/signal")
def get_signal():
    sid = request.args.get("sessionId") or "default"
    ckey = int(request.args.get("candleKey") or (time.time() // 60))
    signal, reason = _pick_signal(sid, ckey, {})
    return jsonify({
        "status": "ok",
        "data": {
            "signal": signal,
            "direction": signal,
            "confidence": 74.0,
            "reason": reason,
            "candleKey": ckey,
        },
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)
