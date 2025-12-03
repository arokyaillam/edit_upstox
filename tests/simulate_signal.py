
import asyncio
import redis.asyncio as redis
import json
import random
from datetime import datetime

REDIS_URL = "redis://localhost:6379"

async def simulate_signal():
    r = redis.from_url(REDIS_URL, decode_responses=True)
    
    print(f"🚀 Simulating Signals to {REDIS_URL}...")
    
    # Dummy Signal Data
    signal = {
        "timestamp": datetime.now().isoformat(),
        "instrument_key": "NSE_FO|NIFTY25DEC24000CE",
        "signal": "STRONG BUY 🚀",
        "pattern": "Long Buildup",
        "sentiment_score": 85.5,
        "market_regime": "Bullish Trend",
        "oi_change": 50000,
        "price_change_pct": 12.5,
        "volume": 1500000,
        "ltp": 145.20,
        "momentum_score": 78,
        "momentum_type": "Gamma Blast",
        "whale_type": "Mega Whale 🐋",
        "alert_type": "Wall Broken",
        "alert_value": 100000,
        "imbalance_ratio": 0.45,
        "tbq": 200000,
        "tsq": 100000
    }
    
    # Publish to Redis
    await r.publish("trade_signals", json.dumps(signal))
    print(f"✅ Published Signal: {signal['signal']} for {signal['instrument_key']}")
    
    # Simulate a Bearish one too
    await asyncio.sleep(2)
    signal["instrument_key"] = "NSE_FO|NIFTY25DEC24000PE"
    signal["signal"] = "PANIC SELL 🚨"
    signal["pattern"] = "Short Buildup"
    signal["sentiment_score"] = -65.0
    signal["oi_change"] = 75000
    signal["price_change_pct"] = -8.5
    signal["whale_type"] = "Large Whale 🐳"
    
    await r.publish("trade_signals", json.dumps(signal))
    print(f"✅ Published Signal: {signal['signal']} for {signal['instrument_key']}")

    await r.aclose()

if __name__ == "__main__":
    asyncio.run(simulate_signal())
