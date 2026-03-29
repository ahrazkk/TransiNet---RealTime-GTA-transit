import asyncio
import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient
from bson import json_util
import psycopg2
import os
from typing import List
from datetime import datetime, timezone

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