import redis.asyncio as redis
import json
import logging

logger = logging.getLogger("cos.event_bus")

class EventBus:
    def __init__(self, redis_url="redis://localhost:6379"):
        self.redis_url = redis_url
        self.client = None
        self.pubsub = None

    async def connect(self):
        self.client = redis.from_url(self.redis_url)
        self.pubsub = self.client.pubsub()
        logger.info("Connected to Redis Event Bus.")

    async def emit(self, channel: str, event_type: str, payload: dict):
        if not self.client:
            logger.warning(f"[MOCK EVENT BUS] Emitted {event_type} to {channel}: {payload}")
            return
        
        message = {
            "type": event_type,
            "payload": payload
        }
        await self.client.publish(channel, json.dumps(message))
        logger.debug(f"Emitted {event_type} to {channel}")

    async def subscribe(self, channel: str, callback):
        if not self.pubsub:
            raise Exception("EventBus pubsub not initialized.")
        
        await self.pubsub.subscribe(channel)
        async for message in self.pubsub.listen():
            if message['type'] == 'message':
                data = json.loads(message['data'])
                await callback(data)

# Singleton instance
event_bus = EventBus()
