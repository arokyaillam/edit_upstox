import asyncio
import sys
import os
import json
from redis.asyncio import Redis

# Fix path to allow importing from app
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

async def test_redis_data():
    """
    Connect to Redis and check if data is flowing.
    """
    print("=" * 60)
    print("🧪 REDIS DATA VERIFICATION")
    print("=" * 60)
    
    redis = Redis(host='localhost', port=6379, decode_responses=True)
    
    try:
        # 1. Check Connection
        await redis.ping()
        print("✅ Redis Connection: OK")
        
        # 2. List all Stream Keys
        keys = await redis.keys("stream:*")
        print(f"\n🔍 Found {len(keys)} active streams:")
        
        if not keys:
            print("   ⚠️  No streams found. Is the Ingestion Service running?")
            print("   👉 Go to Dashboard > Settings > Start Ingestion")
            return

        for key in keys[:5]:  # Show first 5
            print(f"   - {key}")
        if len(keys) > 5:
            print(f"   ... and {len(keys)-5} more")
            
        # 3. Read latest data from first stream
        test_key = keys[0]
        print(f"\n📖 Reading latest data from: {test_key}")
        
        data = await redis.xrevrange(test_key, count=1)
        if data:
            msg_id, msg_data = data[0]
            print(f"   🆔 Message ID: {msg_id}")
            
            # Parse JSON payload
            if 'json' in msg_data:
                payload = json.loads(msg_data['json'])
                ltp = payload.get('marketFF', {}).get('ltpc', {}).get('ltp')
                print(f"   💰 LTP: {ltp}")
                print("   ✅ Data Payload looks valid!")
            else:
                print("   ⚠️  Message format unexpected (no 'json' field)")
        else:
            print("   ⚠️  Stream is empty.")

    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        await redis.close()
        print("\n" + "=" * 60)

if __name__ == "__main__":
    asyncio.run(test_redis_data())
