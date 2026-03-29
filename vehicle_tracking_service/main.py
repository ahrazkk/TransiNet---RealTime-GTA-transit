import os
import time
import json
import requests
import pika
from google.transit import gtfs_realtime_pb2

RABBITMQ_HOST = os.getenv('RABBITMQ_HOST', 'localhost')
RABBITMQ_USER = os.getenv('RABBITMQ_USER', 'transit_admin')
RABBITMQ_PASS = os.getenv('RABBITMQ_PASS', 'secretpassword')

# Multi-agency GTA GTFS-RT feeds
TRANSIT_FEEDS = [
    {
        "agency": "TTC",
        "name": "Toronto Transit Commission",
        "url": "https://bustime.ttc.ca/gtfsrt/vehicles",
    },
    {
        "agency": "MiWay",
        "name": "Mississauga Transit",
        "url": "https://www.miapp.ca/GTFS_RT/Vehicle/VehiclePositions.pb",
    },
]

# GTFS-RT occupancy status enum mapping
OCCUPANCY_NAMES = {
    0: "EMPTY",
    1: "MANY_SEATS_AVAILABLE",
    2: "FEW_SEATS_AVAILABLE",
    3: "STANDING_ROOM_ONLY",
    4: "CRUSHED_STANDING_ROOM_ONLY",
    5: "FULL",
    6: "NOT_ACCEPTING_PASSENGERS",
}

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
            print(f"[Tracker] Connected to RabbitMQ on attempt {attempt + 1}")
            return connection, channel
        except pika.exceptions.AMQPConnectionError as e:
            delay = min(initial_delay * (2 ** attempt), 30)
            print(f"[Tracker] RabbitMQ not ready (attempt {attempt + 1}/{max_retries}), retrying in {delay}s... ({e})")
            time.sleep(delay)
    raise Exception("Could not connect to RabbitMQ after max retries")

def fetch_feed(feed):
    """Fetch and parse a single GTFS-RT feed, returning vehicle payloads."""
    agency = feed["agency"]
    url = feed["url"]
    headers = feed.get("headers", {})
    payloads = []

    try:
        response = requests.get(url, headers=headers, timeout=15)
        if response.status_code != 200:
            print(f"[{agency}] Failed to fetch: HTTP {response.status_code}")
            return payloads

        gtfs_feed = gtfs_realtime_pb2.FeedMessage()
        gtfs_feed.ParseFromString(response.content)

        for entity in gtfs_feed.entity:
            if entity.HasField('vehicle'):
                vehicle = entity.vehicle

                # Extract occupancy as human-readable string
                occ_value = vehicle.occupancy_status
                occ_name = OCCUPANCY_NAMES.get(occ_value, "UNKNOWN")

                # Extract route_id from trip or vehicle label
                route = ""
                if vehicle.HasField('trip') and vehicle.trip.route_id:
                    route = vehicle.trip.route_id
                elif vehicle.vehicle.label:
                    route = vehicle.vehicle.label
                elif vehicle.vehicle.id:
                    route = vehicle.vehicle.id

                payload = {
                    "vehicle_id": vehicle.vehicle.id,
                    "route_id": route or "N/A",
                    "timestamp": vehicle.timestamp,
                    "coordinates": {
                        "latitude": vehicle.position.latitude,
                        "longitude": vehicle.position.longitude,
                    },
                    "speed": vehicle.position.speed if vehicle.position.speed else None,
                    "occupancy_status": occ_name,
                    "agency": agency,
                }
                payloads.append(payload)

        print(f"[{time.strftime('%H:%M:%S')}] [{agency}] Parsed {len(payloads)} vehicles")
    except Exception as e:
        print(f"[{agency}] Error fetching feed: {e}")

    return payloads

def fetch_and_publish():
    print("[*] Starting Multi-Agency Vehicle Tracking Service...")
    print(f"[*] Configured feeds: {[f['agency'] for f in TRANSIT_FEEDS]}")
    connection, channel = get_rabbitmq_channel()

    try:
        while True:
            total = 0
            for feed in TRANSIT_FEEDS:
                payloads = fetch_feed(feed)
                for payload in payloads:
                    channel.basic_publish(
                        exchange='',
                        routing_key='vehicle_updates',
                        body=json.dumps(payload),
                        properties=pika.BasicProperties(delivery_mode=2)
                    )
                total += len(payloads)

            print(f"[{time.strftime('%H:%M:%S')}] Published {total} vehicle updates across {len(TRANSIT_FEEDS)} agencies")
            time.sleep(15)

    except KeyboardInterrupt:
        print("Stopping service...")
    except pika.exceptions.AMQPConnectionError:
        print("[Tracker] RabbitMQ connection lost. Reconnecting...")
        time.sleep(5)
        fetch_and_publish()
    finally:
        try:
            connection.close()
        except Exception:
            pass

if __name__ == "__main__":
    fetch_and_publish()
