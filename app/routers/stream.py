
import asyncio
import json
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.db.redis_client import RedisClient

router = APIRouter()
logger = logging.getLogger("WebSocketStream")

@router.websocket("/ws/signals")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint to stream trade signals to the frontend.
    """
    await websocket.accept()
    logger.info("🔌 Client connected to Signal Stream")
    
    redis = RedisClient()
    await redis.connect()
    pubsub = redis.client.pubsub()
    
    try:
        # Subscribe to the trade_signals channel
        await pubsub.subscribe("trade_signals")
        logger.info("✓ Subscribed to Redis channel: trade_signals")
        
        while True:
            message = await pubsub.get_message(ignore_subscribe_messages=True)
            
            if message:
                # Message format: {'type': 'message', 'pattern': None, 'channel': b'trade_signals', 'data': b'{...}'}
                if message['type'] == 'message':
                    data = message['data'].decode('utf-8')
                    # Forward directly to the WebSocket client
                    await websocket.send_text(data)
            
            # Small sleep to prevent tight loop if no messages
            await asyncio.sleep(0.01)
            
    except WebSocketDisconnect:
        logger.info("⚠️ Client disconnected from Signal Stream")
    except Exception as e:
        logger.error(f"❌ WebSocket Error: {e}")
    finally:
        await pubsub.unsubscribe("trade_signals")
        await redis.disconnect()
        logger.info("👋 Redis connection closed")
