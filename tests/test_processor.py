
import asyncio
import logging
import sys
import os

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.processor import MarketDataProcessor
from app.db.redis_client import RedisClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_processor():
    print("=" * 60)
    print("🧪 TESTING MARKET DATA PROCESSOR")
    print("=" * 60)

    # 1. Connect to Redis to find active streams
    redis = RedisClient()
    await redis.connect()
    
    try:
        keys = await redis.client.keys("stream:*")
        if not keys:
            print("❌ No active streams found in Redis.")
            print("   Please ensure Ingestion Service is RUNNING.")
            return

        print(f"✓ Found {len(keys)} active streams.")
        
        # Pick a sample stream (prefer an option stream)
        sample_key = keys[0].decode('utf-8')
        # Remove 'stream:' prefix to get the instrument identifier expected by processor
        instrument_identifier = sample_key.replace("stream:", "")
        
        print(f"🎯 Testing with Stream: {sample_key}")
        print(f"   Instrument Identifier: {instrument_identifier}")

        # 2. Initialize Processor
        processor = MarketDataProcessor()
        await processor.connect()
        
        # 3. Fetch Ticks
        print("\n⏳ Fetching ticks (last 60 seconds)...")
        ticks = await processor.fetch_ticks(instrument_identifier, duration_seconds=60)
        
        print(f"✓ Fetched {len(ticks)} ticks.")
        
        if ticks:
            last_tick = ticks[-1]
            print("\n📊 Latest Tick Data:")
            print(f"   LTP: {last_tick.get('ltp')}")
            print(f"   LTT: {last_tick.get('ltt')}")
            print(f"   Volume: {last_tick.get('volume')}")
            print(f"   OI: {last_tick.get('oi')}")
            print(f"   IV: {last_tick.get('iv')}")
            
            # Check Depth
            depth = last_tick.get('depth', [])
            print(f"   Depth Levels: {len(depth)}")
            if depth:
                print(f"   Top Bid: {depth[0].get('bidP')} ({depth[0].get('bidQ')})")
                print(f"   Top Ask: {depth[0].get('askP')} ({depth[0].get('askQ')})")

            # 4. Test NumPy Conversion
            print("\n🔢 Testing NumPy Conversion...")
            arrays = processor.get_arrays(ticks)
            print(f"   LTP Array Shape: {arrays['ltp'].shape}")
            print(f"   Bid Prices Shape: {arrays['bid_prices'].shape}")
            
            if len(arrays['ltp']) == len(ticks):
                print("✓ NumPy array conversion successful.")
            else:
                print("❌ NumPy array length mismatch.")
        else:
            print("⚠️  No ticks returned. Stream might be empty or stale.")

        await processor.disconnect()

    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        await redis.disconnect()

if __name__ == "__main__":
    asyncio.run(test_processor())
