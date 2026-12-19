import os
from typing import Optional
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Rahat AI V4 Server")
ACCESS_KEY = os.getenv("BOT_ACCESS_KEY", "RA-VIP-2026")


class ScreenHint(BaseModel):
    curY: float = 0
    openY: float = 0
    hiY: float = 0
    loY: float = 0
    deltaY: float = 0
    posRatio: float = 0.5
    greenSlice: int = 0
    redSlice: int = 0
    midGreen: int = 0
    midRed: int = 0
    upperWick: float = 0
    lowerWick: float = 0
    bodyHeight: float = 0


class ScanRequest(BaseModel):
    accessKey: Optional[str] = None
    sessionId: Optional[str] = None
    asset: Optional[str] = "LIVE_CHART"
    timeframe: Optional[str] = "1M"
    candleSeconds: Optional[int] = 60
    screenHint: Optional[ScreenHint] = None


@app.get("/")
def root():
    return {"status": "online", "service": "rahat-ai-v4", "endpoints": ["/health", "/api/scan"]}


@app.get("/health")
def health():
    return {"ok": True, "runtime": "python-fastapi"}


@app.post("/api/scan")
def api_scan(req: ScanRequest):
    if req.accessKey != ACCESS_KEY:
        return {"signal": "WAIT", "reason": "অ্যাক্সেস কী সঠিক নয়।"}

    hint = req.screenHint or ScreenHint()
    score = (
        (hint.greenSlice - hint.redSlice) * 1.4
        + (hint.midGreen - hint.midRed) * 0.7
        + (hint.lowerWick - hint.upperWick) * 1.6
        + (8.0 if hint.posRatio > 0.65 else (-8.0 if hint.posRatio < 0.35 else 0.0))
        - (hint.deltaY * 0.5)
    )

    if abs(score) < 0.001:
        seed = sum(ord(ch) for ch in (req.sessionId or "rahat"))
        signal = "UP" if seed % 2 == 0 else "DOWN"
    else:
        signal = "UP" if score > 0 else "DOWN"

    reason = (
        "সার্ভার বিশ্লেষণে বায়ার চাপ বেশি।"
        if signal == "UP"
        else "সার্ভার বিশ্লেষণে সেলার চাপ বেশি।"
    )

    return {
        "signal": signal,
        "reason": reason,
        "asset": req.asset or "LIVE_CHART",
        "timeframe": req.timeframe or "1M",
        "candleSeconds": req.candleSeconds or 60,
    }
