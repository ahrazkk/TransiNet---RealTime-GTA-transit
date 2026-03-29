import os
import json
import time
import pika
from pymongo import MongoClient, ASCENDING
from datetime import datetime, timezone

RABBITMQ_HOST = os.getenv('RABBITMQ_HOST', 'localhost')
RABBITMQ_USER = os.getenv('RABBITMQ_USER', 'transit_admin')
RABBITMQ_PASS = os.getenv('RABBITMQ_PASS', 'secretpassword')
MONGO_URI = os.getenv('MONGO_URI', 'mongodb://mongo_admin:secretpassword@localhost:27017/')

# Connect to MongoDB
print("[DataService] Connecting to MongoDB...")
mongo_client = MongoClient(MONGO_URI)
db = mongo_client['transit_db']
live_collection = db['live_vehicles']
history_collection = db['historical_telemetry']

# Create compound index for multi-agency support
live_collection.create_index([("vehicle_id", ASCENDING), ("agency", ASCENDING)], unique=True)
history_collection.create_index([("timestamp", ASCENDING)])
history_collection.create_index([("route_id", ASCENDING)])
history_collection.create_index([("route_id", ASCENDING), ("timestamp", ASCENDING)])
history_collection.create_index([("route_id", ASCENDING), ("vehicle_id", ASCENDING), ("timestamp", ASCENDING)])

def callback(ch, method, properties, body):
    try:
        payload = json.loads(body.decode('utf-8'))

        timestamp = int(payload.get('timestamp', time.time()))
        payload['recorded_at'] = datetime.fromtimestamp(timestamp, tz=timezone.utc)

        vehicle_id = payload.get('vehicle_id')
        agency = payload.get('agency', 'TTC')

        if vehicle_id:
            # Upsert by compound key (vehicle_id + agency) to avoid cross-agency collisions
            live_collection.update_one(
                {'vehicle_id': vehicle_id, 'agency': agency},
                {'$set': payload},
                upsert=True
            )

        # Append to historical collection for AI/ML training
        history_record = payload.copy()
        history_collection.insert_one(history_record)

        print(f"[DataService] Bus {vehicle_id} ({agency}) Route {payload.get('route_id')} | {payload.get('occupancy_status')}")

        ch.basic_ack(delivery_tag=method.delivery_tag)

    except Exception as e:
        print(f"[DataService] Error processing message: {e}")
        ch.basic_ack(delivery_tag=method.delivery_tag)

def get_rabbitmq_channel(max_retries=30, initial_delay=2):
    """Connect to RabbitMQ with exponential backoff retry."""
    for attempt in range(max_retries):
        try:
            credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS)
            parameters = pika.ConnectionParameters(
                RABBITMQ_HOST, 5672, '/', credentials,
                heartbeat=600,
                blocked_connection_timeout=300
            )
            connection = pika.BlockingConnection(parameters)
            channel = connection.channel()
            channel.queue_declare(queue='vehicle_updates', durable=True)
            print(f"[DataService] Connected to RabbitMQ on attempt {attempt + 1}")
            return connection, channel
        except pika.exceptions.AMQPConnectionError as e:
            delay = min(initial_delay * (2 ** attempt), 30)
            print(f"[DataService] RabbitMQ not ready (attempt {attempt + 1}/{max_retries}), retrying in {delay}s... ({e})")
            time.sleep(delay)
    raise Exception("Could not connect to RabbitMQ after max retries")

def start_consuming():
    print("[*] Starting Transit Data Service...")
    connection, channel = get_rabbitmq_channel()

    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue='vehicle_updates', on_message_callback=callback)

    print("[*] Transit Data Service is waiting for Vehicle Updates. To exit press CTRL+C")
    channel.start_consuming()

if __name__ == "__main__":
    start_consuming()
