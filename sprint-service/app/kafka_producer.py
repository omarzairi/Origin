import json

from aiokafka import AIOKafkaProducer

producer = None

async def start_producer():
    global producer
    try:
        producer = AIOKafkaProducer(bootstrap_servers="kafka:29092")
        await producer.start()
        print("Kafka producer connecté ✅")
    except Exception as e:
        print(f"Kafka non disponible: {e}")
        producer = None

async def stop_producer():
    global producer
    if producer:
        try:
            await producer.stop()
        except Exception:
            pass

async def emit_event(topic: str, event: dict):
    global producer
    if producer:
        try:
            await producer.send_and_wait(
                topic,
                json.dumps(event).encode("utf-8")
            )
        except Exception as e:
            print(f"Kafka emit error: {e}")