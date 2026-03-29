import requests
from google.transit import gtfs_realtime_pb2
from datetime import datetime, timezone

VEHICLE_POSITIONS_URL = "https://bustime.ttc.ca/gtfsrt/vehicles"

def generate_vehicle_positions():
    feed = gtfs_realtime_pb2.FeedMessage()
    
    response = requests.get(VEHICLE_POSITIONS_URL, timeout=10)
    feed.ParseFromString(response.content)

    vehicles = []
    for entity in feed.entity:
        if not entity.HasField("vehicle"):
            continue
        v = entity.vehicle
        vehicles.append({
            "vehicle_id":      v.vehicle.id,
            "route_id":        v.trip.route_id,
            "route_name":      f"TTC Route {v.trip.route_id}",
            "timestamp":       datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            "coordinates": {
                "latitude":  v.position.latitude,
                "longitude": v.position.longitude,
            },
            "heading_degrees": int(v.position.bearing),
            "speed_kmh":       round((v.position.speed or 0) * 3.6, 1),
            "status":          str(v.current_status),
            "delay_minutes":   0,
            "passenger_count": None,   # not in this feed
            "occupancy":       str(v.occupancy_status) if v.HasField("occupancy_status") else "Unknown",
            "next_stop":       v.stop_id,
        })

    return vehicles