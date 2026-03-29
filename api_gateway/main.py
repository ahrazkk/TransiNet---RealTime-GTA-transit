import asyncio
import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient
from bson import json_util
import psycopg2
import os
from typing import List
from datetime import datetime, timezone, timedelta
import time as _time

app = FastAPI(title="Transit API Gateway")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongo_admin:secretpassword@localhost:27017/")
PG_HOST = os.getenv("PG_HOST", "postgres")
PG_DB = os.getenv("PG_DB", "transit_schedules")
PG_USER = os.getenv("PG_USER", "transit_admin")
PG_PASS = os.getenv("PG_PASS", "secretpassword")

client = MongoClient(MONGO_URI)
db = client.transit_db
live_collection = db.live_vehicles
history_collection = db.historical_telemetry

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        print(f"[Gateway] New WebSocket Connection. Total: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            print(f"[Gateway] WebSocket Disconnected. Total: {len(self.active_connections)}")

    async def broadcast(self, message: str):
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                print(f"[Gateway] Error broadcasting to client: {e}")
                disconnected.append(connection)
        for conn in disconnected:
            self.disconnect(conn)

manager = ConnectionManager()

def serialize_mongo(records):
    """Serialize MongoDB records to JSON-safe dicts."""
    serialized = []
    for r in records:
        r.pop("_id", None)
        if "recorded_at" in r and hasattr(r["recorded_at"], "isoformat"):
            r["recorded_at"] = r["recorded_at"].isoformat()
        serialized.append(r)
    return serialized

# --- REST Endpoints ---

@app.get("/api/historical/")
async def get_historical(filters: str = None, page: int = 1, limit: int = 50):
    query = {}
    if filters:
        try:
            f_dict = json.loads(filters)
            if f_dict.get('route'):
                query['route_id'] = f_dict['route']
            if f_dict.get('agency'):
                query['agency'] = f_dict['agency']
            if f_dict.get('vehicle_id'):
                query['vehicle_id'] = f_dict['vehicle_id']
        except Exception:
            pass

    skip = (page - 1) * limit
    records = list(history_collection.find(query, {"_id": 0}).sort("timestamp", -1).skip(skip).limit(limit))
    total = history_collection.count_documents(query)
    return {"records": serialize_mongo(records), "total": total, "page": page, "limit": limit}

@app.get("/api/predictions/")
async def get_predictions():
    """Fetch AI optimization predictions from PostgreSQL."""
    try:
        conn = psycopg2.connect(host=PG_HOST, dbname=PG_DB, user=PG_USER, password=PG_PASS)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT route_id, predicted_occupancy_level, recommended_dispatch_buses, target_time, created_at
            FROM optimized_dispatch_schedules
            ORDER BY created_at DESC
            LIMIT 50
        """)
        rows = cursor.fetchall()
        conn.close()
        predictions = []
        for row in rows:
            predictions.append({
                "route_id": row[0],
                "predicted_occupancy": round(row[1], 3),
                "recommended_buses": row[2],
                "target_time": row[3].isoformat() if row[3] else None,
                "created_at": row[4].isoformat() if row[4] else None,
            })
        return {"predictions": predictions}
    except Exception as e:
        return {"predictions": [], "error": str(e)}

@app.get("/api/health/")
async def health_check():
    """Check connectivity to MongoDB, PostgreSQL, and RabbitMQ."""
    status = {}

    # MongoDB
    try:
        client.admin.command("ping")
        vehicle_count = live_collection.count_documents({})
        status["mongodb"] = {"status": "connected", "live_vehicles": vehicle_count}
    except Exception as e:
        status["mongodb"] = {"status": "disconnected", "error": str(e)}

    # PostgreSQL
    try:
        conn = psycopg2.connect(host=PG_HOST, dbname=PG_DB, user=PG_USER, password=PG_PASS, connect_timeout=3)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM optimized_dispatch_schedules")
        count = cursor.fetchone()[0]
        conn.close()
        status["postgresql"] = {"status": "connected", "predictions": count}
    except Exception as e:
        status["postgresql"] = {"status": "disconnected", "error": str(e)}

    # RabbitMQ - check via management API
    try:
        import requests as http_requests
        rmq_host = os.getenv("RABBITMQ_HOST", "rabbitmq")
        rmq_user = os.getenv("RABBITMQ_USER", "transit_admin")
        rmq_pass = os.getenv("RABBITMQ_PASS", "secretpassword")
        resp = http_requests.get(f"http://{rmq_host}:15672/api/queues", auth=(rmq_user, rmq_pass), timeout=3)
        if resp.status_code == 200:
            queues = resp.json()
            vehicle_queue = next((q for q in queues if q["name"] == "vehicle_updates"), None)
            msg_count = vehicle_queue["messages"] if vehicle_queue else 0
            status["rabbitmq"] = {"status": "connected", "queued_messages": msg_count}
        else:
            status["rabbitmq"] = {"status": "degraded", "http_status": resp.status_code}
    except Exception as e:
        status["rabbitmq"] = {"status": "disconnected", "error": str(e)}

    return status

@app.get("/api/stats/")
async def get_stats():
    """Return aggregate stats for the landing page."""
    try:
        vehicle_count = live_collection.count_documents({})
        agencies = live_collection.distinct("agency")
        routes = live_collection.distinct("route_id")
        history_count = history_collection.estimated_document_count()
        return {
            "active_vehicles": vehicle_count,
            "agencies": len(agencies) if agencies else 1,
            "routes_monitored": len(routes),
            "data_points": history_count,
        }
    except Exception:
        return {"active_vehicles": 0, "agencies": 0, "routes_monitored": 0, "data_points": 0}

OCC_MAP = {"EMPTY": 0, "MANY_SEATS_AVAILABLE": 0.2, "FEW_SEATS_AVAILABLE": 0.4,
           "STANDING_ROOM_ONLY": 0.7, "CRUSHED_STANDING_ROOM_ONLY": 0.85,
           "FULL": 1.0, "NOT_ACCEPTING_PASSENGERS": 1.0, "UNKNOWN": 0.3}

# --- Route & Analytics Endpoints ---

@app.get("/api/routes/")
async def get_routes():
    pipeline = [
        {"$group": {
            "_id": "$route_id",
            "count": {"$sum": 1},
            "agencies": {"$addToSet": "$agency"},
            "last_lat": {"$last": "$coordinates.latitude"},
            "last_lng": {"$last": "$coordinates.longitude"},
        }},
        {"$match": {"_id": {"$ne": None}}},
        {"$sort": {"count": -1}},
    ]
    results = list(history_collection.aggregate(pipeline))
    return {"routes": [
        {"route_id": r["_id"], "record_count": r["count"],
         "agencies": r.get("agencies", []), "center": [r.get("last_lat"), r.get("last_lng")]}
        for r in results if r["_id"] and r["_id"] != ""
    ]}

@app.get("/api/routes/{route_id}/shape")
async def get_route_shape(route_id: str):
    # Find vehicle with most records on this route for cleanest trace
    pipeline = [
        {"$match": {"route_id": route_id, "coordinates.latitude": {"$exists": True}}},
        {"$group": {"_id": "$vehicle_id", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 1}
    ]
    top = list(history_collection.aggregate(pipeline))
    if not top:
        return {"route_id": route_id, "shape": []}

    records = list(history_collection.find(
        {"route_id": route_id, "vehicle_id": top[0]["_id"],
         "coordinates.latitude": {"$exists": True}},
        {"coordinates": 1, "timestamp": 1, "_id": 0}
    ).sort("timestamp", 1).limit(2000))

    step = max(1, len(records) // 200)
    sampled = records[::step]
    shape = []
    for r in sampled:
        lat, lng = r["coordinates"]["latitude"], r["coordinates"]["longitude"]
        if shape and abs(shape[-1][0] - lat) < 0.0004 and abs(shape[-1][1] - lng) < 0.0004:
            continue
        shape.append([lat, lng])

    return {"route_id": route_id, "shape": shape}

@app.get("/api/routes/{route_id}/analytics")
async def get_route_analytics(route_id: str, days: int = 7):
    cutoff_ts = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())

    # Hourly breakdown
    pipeline_hourly = [
        {"$match": {"route_id": route_id, "timestamp": {"$gte": cutoff_ts}}},
        {"$addFields": {"dt": {"$toDate": {"$multiply": ["$timestamp", 1000]}}}},
        {"$group": {
            "_id": {"$hour": "$dt"},
            "count": {"$sum": 1},
            "statuses": {"$push": "$occupancy_status"},
            "avg_speed": {"$avg": "$speed"},
        }},
        {"$sort": {"_id": 1}}
    ]
    hourly_raw = list(history_collection.aggregate(pipeline_hourly))
    hourly = []
    for h in hourly_raw:
        occ_vals = [OCC_MAP.get(s, 0.3) for s in h["statuses"]]
        avg_occ = sum(occ_vals) / len(occ_vals) if occ_vals else 0
        hourly.append({
            "hour": h["_id"], "record_count": h["count"],
            "avg_occupancy": round(avg_occ, 3),
            "avg_speed_kmh": round((h["avg_speed"] or 0) * 3.6, 1),
        })

    # Day-of-week breakdown
    pipeline_dow = [
        {"$match": {"route_id": route_id, "timestamp": {"$gte": cutoff_ts}}},
        {"$addFields": {"dt": {"$toDate": {"$multiply": ["$timestamp", 1000]}}}},
        {"$group": {
            "_id": {"$dayOfWeek": "$dt"},
            "count": {"$sum": 1},
            "statuses": {"$push": "$occupancy_status"},
        }},
        {"$sort": {"_id": 1}}
    ]
    day_names = {1: "Sun", 2: "Mon", 3: "Tue", 4: "Wed", 5: "Thu", 6: "Fri", 7: "Sat"}
    dow_raw = list(history_collection.aggregate(pipeline_dow))
    by_day = []
    for d in dow_raw:
        occ_vals = [OCC_MAP.get(s, 0.3) for s in d["statuses"]]
        avg_occ = sum(occ_vals) / len(occ_vals) if occ_vals else 0
        by_day.append({
            "day": day_names.get(d["_id"], str(d["_id"])), "day_num": d["_id"],
            "record_count": d["count"], "avg_occupancy": round(avg_occ, 3),
        })

    peak_hours = sorted(hourly, key=lambda x: x["avg_occupancy"], reverse=True)[:3]
    offpeak_hours = sorted(hourly, key=lambda x: x["avg_occupancy"])[:3]
    live = list(live_collection.find({"route_id": route_id}, {"_id": 0}))

    return {
        "route_id": route_id, "days_analyzed": days,
        "hourly": hourly, "by_day_of_week": by_day,
        "peak_hours": [h["hour"] for h in peak_hours],
        "offpeak_hours": [h["hour"] for h in offpeak_hours],
        "live_vehicle_count": len(live),
        "live_vehicles": serialize_mongo(live),
    }

@app.get("/api/analytics/overview")
async def get_analytics_overview(days: int = 7):
    cutoff_ts = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp())

    pipeline = [
        {"$match": {"timestamp": {"$gte": cutoff_ts}}},
        {"$group": {
            "_id": "$route_id",
            "count": {"$sum": 1},
            "statuses": {"$push": "$occupancy_status"},
            "avg_speed": {"$avg": "$speed"},
        }},
        {"$sort": {"count": -1}},
        {"$limit": 20}
    ]
    routes_raw = list(history_collection.aggregate(pipeline))
    routes = []
    for r in routes_raw:
        if not r["_id"] or r["_id"] == "":
            continue
        occ_vals = [OCC_MAP.get(s, 0.3) for s in r["statuses"]]
        avg_occ = sum(occ_vals) / len(occ_vals) if occ_vals else 0
        routes.append({
            "route_id": r["_id"], "record_count": r["count"],
            "avg_occupancy": round(avg_occ, 3),
            "avg_speed_kmh": round((r["avg_speed"] or 0) * 3.6, 1),
            "recommended_buses": 5 + int(avg_occ * 5),
        })

    pipeline_hours = [
        {"$match": {"timestamp": {"$gte": cutoff_ts}}},
        {"$addFields": {"dt": {"$toDate": {"$multiply": ["$timestamp", 1000]}}}},
        {"$group": {"_id": {"$hour": "$dt"}, "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    busiest_hours = list(history_collection.aggregate(pipeline_hours))

    return {
        "routes": routes,
        "busiest_hours": [{"hour": h["_id"], "count": h["count"]} for h in busiest_hours],
    }

@app.get("/api/heatmap/")
async def get_heatmap(hours: int = 6):
    cutoff_ts = int((datetime.now(timezone.utc) - timedelta(hours=hours)).timestamp())
    high_occ = ["STANDING_ROOM_ONLY", "CRUSHED_STANDING_ROOM_ONLY", "FULL", "NOT_ACCEPTING_PASSENGERS"]

    pipeline = [
        {"$match": {"timestamp": {"$gte": cutoff_ts}, "occupancy_status": {"$in": high_occ},
                     "coordinates.latitude": {"$exists": True}}},
        {"$project": {"lat": "$coordinates.latitude", "lng": "$coordinates.longitude",
                      "occ": "$occupancy_status", "_id": 0}},
        {"$limit": 5000}
    ]
    points = list(history_collection.aggregate(pipeline))
    intensity = {"STANDING_ROOM_ONLY": 0.5, "CRUSHED_STANDING_ROOM_ONLY": 0.8,
                 "FULL": 1.0, "NOT_ACCEPTING_PASSENGERS": 1.0}
    return {"points": [[p["lat"], p["lng"], intensity.get(p["occ"], 0.5)] for p in points], "count": len(points)}

@app.get("/api/alerts/")
async def get_alerts():
    alerts = []

    # Overcrowded routes
    high_occ = ["STANDING_ROOM_ONLY", "CRUSHED_STANDING_ROOM_ONLY", "FULL"]
    crowded = list(live_collection.find({"occupancy_status": {"$in": high_occ}},
                                        {"_id": 0, "vehicle_id": 1, "route_id": 1, "occupancy_status": 1}))
    route_crowding = {}
    for v in crowded:
        route_crowding.setdefault(v.get("route_id", "?"), []).append(v)
    for rid, vehicles in route_crowding.items():
        if len(vehicles) >= 2:
            alerts.append({
                "type": "overcrowding", "severity": "high" if len(vehicles) >= 4 else "medium",
                "route_id": rid, "message": f"Route {rid}: {len(vehicles)} vehicles at high occupancy",
                "vehicle_count": len(vehicles),
            })

    # Route gaps: routes active yesterday but not now
    live_routes = set(live_collection.distinct("route_id"))
    cutoff_ts = int((datetime.now(timezone.utc) - timedelta(days=1)).timestamp())
    hist_routes = set(history_collection.distinct("route_id", {"timestamp": {"$gte": cutoff_ts}}))
    missing = hist_routes - live_routes - {"", "N/A", None}
    for rid in list(missing)[:5]:
        alerts.append({
            "type": "route_gap", "severity": "medium", "route_id": rid,
            "message": f"Route {rid}: no active vehicles (expected based on history)",
        })

    return {"alerts": alerts, "count": len(alerts)}

_shapes_cache = {"data": None, "ts": 0}

@app.get("/api/routes/shapes/all")
async def get_all_route_shapes():
    if _shapes_cache["data"] and (_time.time() - _shapes_cache["ts"]) < 300:
        return _shapes_cache["data"]

    routes = live_collection.distinct("route_id")
    shapes = {}
    for route_id in routes:
        if not route_id or route_id in ("N/A", ""):
            continue
        pipeline = [
            {"$match": {"route_id": route_id, "coordinates.latitude": {"$exists": True}}},
            {"$group": {"_id": "$vehicle_id", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}}, {"$limit": 1}
        ]
        top = list(history_collection.aggregate(pipeline))
        if not top:
            continue
        records = list(history_collection.find(
            {"route_id": route_id, "vehicle_id": top[0]["_id"],
             "coordinates.latitude": {"$exists": True}},
            {"coordinates": 1, "timestamp": 1, "_id": 0}
        ).sort("timestamp", 1).limit(1000))
        step = max(1, len(records) // 100)
        shape = []
        for r in records[::step]:
            lat, lng = r["coordinates"]["latitude"], r["coordinates"]["longitude"]
            if shape and abs(shape[-1][0] - lat) < 0.0005 and abs(shape[-1][1] - lng) < 0.0005:
                continue
            shape.append([lat, lng])
        if len(shape) >= 2:
            shapes[route_id] = shape

    result = {"shapes": shapes, "route_count": len(shapes)}
    _shapes_cache["data"] = result
    _shapes_cache["ts"] = _time.time()
    return result

# --- WebSocket Endpoint (FIXED: no longer blocks on receive_text) ---

@app.websocket("/api/ws/live")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            try:
                # Wait for client messages with timeout for keepalive
                await asyncio.wait_for(websocket.receive_text(), timeout=30)
            except asyncio.TimeoutError:
                # Send keepalive ping to detect dead connections
                await websocket.send_text(json.dumps({"type": "ping"}))
    except (WebSocketDisconnect, Exception):
        manager.disconnect(websocket)

# Background task polling MongoDB to broadcast IoT updates
async def poll_live_data():
    print("[Gateway] Background Poller Started. Waiting for WebSocket clients...")
    while True:
        if manager.active_connections:
            try:
                vehicles = list(live_collection.find({}, {"_id": 0}))
                if vehicles:
                    payload = json.dumps({
                        "type": "live_update",
                        "count": len(vehicles),
                        "vehicles": serialize_mongo(vehicles),
                        "timestamp": datetime.now(timezone.utc).isoformat()
                    })
                    await manager.broadcast(payload)
            except Exception as e:
                print(f"[Gateway] Polling error: {e}")
        await asyncio.sleep(2)

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(poll_live_data())

if __name__ == "__main__":
    import uvicorn
    print("[*] Starting Phase 4 API Gateway on port 8000...")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)