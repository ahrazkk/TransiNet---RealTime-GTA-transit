import grpc
import sys
import os
import time
import psycopg2
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from datetime import datetime, timedelta
from pymongo import MongoClient

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import transit_pb2
import transit_pb2_grpc

PG_HOST = os.getenv("PG_HOST", "localhost")
PG_DB = os.getenv("PG_DB", "transit_schedules")
PG_USER = os.getenv("PG_USER", "pg_admin")
PG_PASS = os.getenv("PG_PASS", "secretpassword")
MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongo_admin:secretpassword@localhost:27017/")

def init_db():
    conn = psycopg2.connect(host=PG_HOST, dbname=PG_DB, user=PG_USER, password=PG_PASS)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS optimized_dispatch_schedules (
            id SERIAL PRIMARY KEY,
            route_id VARCHAR(50),
            predicted_occupancy_level FLOAT,
            recommended_dispatch_buses INT,
            target_time TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    return conn, cursor

def get_active_routes():
    """Query MongoDB for the most active routes instead of hardcoding."""
    try:
        mongo_client = MongoClient(MONGO_URI)
        db = mongo_client['transit_db']
        pipeline = [
            {"$group": {"_id": "$route_id", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
            {"$limit": 10}
        ]
        results = list(db.historical_telemetry.aggregate(pipeline))
        mongo_client.close()
        routes = [r["_id"] for r in results if r["_id"] and r["_id"] != "UNKNOWN"]
        return routes if routes else ["504"]
    except Exception as e:
        print(f"[Scheduler] Could not query MongoDB for routes: {e}")
        return ["504"]

def run_ml_optimization(records, route_id, conn, cursor):
    print(f"\n[Scheduler-AI] Running ML optimization for Route {route_id}...")
    if len(records) < 10:
        print(f"[Scheduler-AI] Not enough data for Route {route_id} ({len(records)} records). Skipping.")
        return

    data = []
    occ_map = {"EMPTY": 0, "MANY_SEATS_AVAILABLE": 0.2, "FEW_SEATS_AVAILABLE": 0.4,
               "STANDING_ROOM_ONLY": 0.7, "CRUSHED_STANDING_ROOM_ONLY": 0.85,
               "FULL": 1.0, "NOT_ACCEPTING_PASSENGERS": 1.0, "UNKNOWN": 0.3}

    for r in records:
        occ_val = occ_map.get(r.occupancy_status.upper(), 0.3)
        try:
            ts = float(r.timestamp)
        except (ValueError, TypeError):
            continue
        data.append({"timestamp": ts, "occupancy": occ_val})

    if len(data) < 5:
        return

    df = pd.DataFrame(data)
    df['datetime'] = pd.to_datetime(df['timestamp'], unit='s', errors='coerce')
    df = df.dropna(subset=['datetime'])
    df['hour'] = df['datetime'].dt.hour
    df['minute'] = df['datetime'].dt.minute
    df['day_of_week'] = df['datetime'].dt.dayofweek

    X = df[['hour', 'minute', 'day_of_week']]
    y = df['occupancy']

    model = RandomForestRegressor(n_estimators=20, random_state=42)
    model.fit(X, y)

    next_hour = datetime.now() + timedelta(hours=1)
    X_pred = pd.DataFrame([{'hour': next_hour.hour, 'minute': 0, 'day_of_week': next_hour.weekday()}])
    predicted_occupancy = model.predict(X_pred)[0]

    recommended_buses = 5 + int(predicted_occupancy * 5)

    print(f"[Scheduler-AI] Route {route_id} at {next_hour.strftime('%H:%M')}: Occupancy ~{predicted_occupancy:.2f}, Dispatch: {recommended_buses} buses")

    cursor.execute('''
        INSERT INTO optimized_dispatch_schedules (route_id, predicted_occupancy_level, recommended_dispatch_buses, target_time)
        VALUES (%s, %s, %s, %s)
    ''', (route_id, float(predicted_occupancy), recommended_buses, next_hour))
    conn.commit()

def run_optimization():
    time.sleep(5)  # Wait for other services

    GRPC_HOST = os.getenv('GRPC_HOST', 'localhost')
    print(f"[*] Scheduler Service connecting to gRPC ({GRPC_HOST}:50051)...")

    conn = None
    try:
        conn, cursor = init_db()
        print("[Scheduler] PostgreSQL connection established.")

        # Get active routes dynamically from MongoDB
        active_routes = get_active_routes()
        print(f"[Scheduler] Active routes to optimize: {active_routes}")

        with grpc.insecure_channel(f'{GRPC_HOST}:50051') as channel:
            stub = transit_pb2_grpc.TransitDataStub(channel)

            for route_id in active_routes[:5]:  # Optimize top 5 routes
                try:
                    print(f"\n[Scheduler] gRPC -> GetHistoricalData(route_id='{route_id}')")
                    start_time = time.time()
                    response = stub.GetHistoricalData(
                        transit_pb2.HistoricalRequest(route_id=route_id, days_back=30)
                    )
                    elapsed = round((time.time() - start_time) * 1000, 2)
                    print(f"[Scheduler] Received {len(response.records)} records in {elapsed}ms")
                    run_ml_optimization(response.records, route_id, conn, cursor)
                except grpc.RpcError as e:
                    print(f"[gRPC Error] Route {route_id}: {e.code()}: {e.details()}")

    except Exception as e:
        print(f"[Scheduler Error] {e}")
    finally:
        if conn:
            conn.close()

if __name__ == '__main__':
    while True:
        run_optimization()
        time.sleep(60)
