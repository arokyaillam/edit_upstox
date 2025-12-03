
import asyncio
import redis.asyncio as redis
import os
import json
from dotenv import load_dotenv

load_dotenv()

REDIS_URL = f"redis://{os.getenv('REDIS_HOST', 'localhost')}:{os.getenv('REDIS_PORT', 6379)}"

async def verify_flow():
    print(f"🔌 Connecting to Redis at {REDIS_URL}...")
    r = redis.from_url(REDIS_URL, decode_responses=True)
    
    try:
        # 1. Check for Ingestion Data (Streams)
        print("\n🔍 Checking Ingestion Data (Streams)...")
        stream_keys = await r.keys("stream:ticks:*")
        if stream_keys:
            print(f"✅ Found {len(stream_keys)} active data streams.")
            # Check last entry of one stream
            last_entry = await r.xrevrange(stream_keys[0], count=1)
            print(f"   Sample Data ({stream_keys[0]}): {last_entry}")
        else:
            print("❌ No data streams found. Ingestion might not be running.")

        # 2. Check for Signals (Pub/Sub)
        print("\n👂 Listening for Signals (Channel: trade_signals)...")
        pubsub = r.pubsub()
        await pubsub.subscribe("trade_signals")
        
        print("   Waiting for 10 seconds...")
        try:
            async with asyncio.timeout(10):
                async for message in pubsub.listen():
                    if message["type"] == "message":
                        print(f"✅ Received Signal: {message['data']}")
                        break
        except asyncio.TimeoutError:
            print("❌ No signals received in 10 seconds.")
            
    finally:
        await r.aclose()

if __name__ == "__main__":
    asyncio.run(verify_flow())
