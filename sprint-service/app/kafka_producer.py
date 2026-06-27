import json
from aiokafka import AIOKafkaProducer
from app.config import settings

producer = None

async def start_producer():
    global producer
    producer = AIOKafkaProducer(
          bootstrap_servers="kafka:29092"
    )
    await producer.start()

async def stop_producer():
    global producer
    if producer:
        await producer.stop()

async def emit_event(topic: str, event: dict):
    global producer
    if producer:
        await producer.send_and_wait(
            topic,
            json.dumps(event).encode("utf-8")
        )