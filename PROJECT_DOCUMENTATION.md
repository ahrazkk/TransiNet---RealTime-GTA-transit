# TransitNET — Technical Documentation

Extended technical reference for the Public Transit Optimization & Tracking System. For setup instructions and architecture overview, see [README.md](./README.md).

---

## Technology Stack

| Layer | Technology | Version | Purpose |
|-------|-----------|---------|---------|
| Frontend Framework | React | 19 | Component-based UI |
| Build Tool | Vite | 8 | Fast dev server with HMR |
| UI Library | Material UI (MUI) | 7 | Dark theme, component system |
| 3D Map Engine | deck.gl + MapLibre GL | 9 / 4 | WebGL vehicle rendering, 3D tilted map |
| Charts | Recharts | 2 | Data visualization |
| Animations | Framer Motion | 11 | Page transitions, scroll effects |
| Backend Framework | FastAPI | 0.135+ | Async REST + WebSocket |
| Message Broker | RabbitMQ | 3 | Pub/Sub event streaming |
| Document Database | MongoDB | 7 | Telemetry storage |
| Relational Database | PostgreSQL | 15 | ML predictions, schedules |
| Inter-Service RPC | gRPC + Protocol Buffers | proto3 | Fast binary data transfer |
| ML Pipeline | Scikit-Learn | 1.x | RandomForestRegressor |
| Containerization | Docker Compose | 3.8 | Multi-container orchestration |

---

## API Reference

### REST Endpoints (API Gateway — port 8000)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/historical/` | Paginated historical telemetry. Query params: `page`, `per_page`, `filters` (JSON: `route_id`, `vehicle_id`) |
| GET | `/api/predictions/` | ML predictions from PostgreSQL |
| GET | `/api/health/` | Infrastructure connectivity status (MongoDB, PostgreSQL, RabbitMQ) |
| GET | `/api/stats/` | Aggregate statistics (total records, vehicle counts, collection sizes) |
| GET | `/api/routes/shapes/` | Route geographic shapes from historical data |
| GET | `/api/routes/{route_id}/analytics/` | Per-route analytics (vehicle count, avg speed, occupancy distribution) |
| GET | `/api/alerts/` | System alerts (crowding, speed anomalies, stale data) |
| GET | `/api/heatmap/` | Geographic density data for heatmap rendering |
| WS | `/api/ws/live` | WebSocket — streams `{ type: "live_update", vehicles: [...] }` |

### gRPC Interface (Transit Data Service — port 50051)

Defined in `protos/transit.proto`:

```protobuf
service TransitData {
    rpc GetHistoricalData (HistoricalRequest) returns (HistoricalResponse);
}

message HistoricalRequest {
    string route_id = 1;
    int32 days_back = 2;
}

message HistoricalResponse {
    repeated TelemetryData records = 1;
}
```

Used internally by the Scheduler Service to fetch bulk historical records for ML training. gRPC was chosen over REST here because it transfers thousands of records as compressed binary protobuf — significantly faster for inter-service bulk data.

---

## Data Models

### MongoDB: `live_vehicles` collection

Stores the latest known state of each vehicle. Upserted on `(vehicle_id, agency)`.

```json
{
    "vehicle_id": "4712",
    "agency": "TTC",
    "route_id": "504",
    "coordinates": { "latitude": 43.6532, "longitude": -79.3832 },
    "speed": 8.5,
    "occupancy_status": "FEW_SEATS_AVAILABLE",
    "recorded_at": "2026-03-29T14:32:00Z"
}
```

### MongoDB: `historical_telemetry` collection

Append-only archive of every vehicle update received. Indexed on `recorded_at` and `route_id`.

### PostgreSQL: `optimized_dispatch_schedules` table

| Column | Type | Description |
|--------|------|-------------|
| id | SERIAL | Primary key |
| route_id | VARCHAR | Transit route identifier |
| predicted_occupancy | FLOAT | ML-predicted occupancy (0.0–1.0) |
| recommended_action | VARCHAR | `increase_frequency` / `normal` / `reduce_frequency` |
| prediction_time | TIMESTAMP | When the prediction was generated |
| model_accuracy | FLOAT | R-squared score of the model that produced this prediction |

---

## Frontend Architecture

### Routing

| Path | Component | Data Source |
|------|-----------|-------------|
| `/` | Landing.jsx | Static + `/api/stats/` |
| `/map` | Map.jsx | WebSocket `/api/ws/live` |
| `/historical` | Historical.jsx | `/api/historical/` |
| `/trends` | Trends.jsx | `/api/predictions/` |
| `/routes` | RouteExplorer.jsx | `/api/routes/` |
| `/compare` | Compare.jsx | `/api/routes/{id}/analytics/` |
| `/analytics` | Analytics.jsx | `/api/stats/` + `/api/historical/` |
| `/admin` | Admin.jsx | `/api/health/` |

### Live Map Stack

The map page uses a WebGL rendering pipeline:

```
deck.gl (DeckGL wrapper)
  ├── ScatterplotLayer  — vehicle dots (core, colored by agency)
  ├── ScatterplotLayer  — vehicle glow (larger, semi-transparent)
  ├── PathLayer         — route shapes (when overlay enabled)
  ├── PathLayer         — selected vehicle trail (dashed)
  └── HeatmapLayer      — vehicle density (when overlay enabled)
        │
        └── MapLibre GL base map
              └── CARTO Dark Matter vector tiles
              └── 3D building extrusion layer (fill-extrusion, zoom 13+)
```

### WebSocket Hook

`useWebSocket.js` implements auto-reconnecting WebSocket with:
- Exponential backoff (1s → 2s → 4s → ... → 30s max)
- Heartbeat ping every 20 seconds
- Clean unmount disconnection
- State enum: `CONNECTING`, `OPEN`, `CLOSED`

---

## Docker Networking

All services communicate over Docker's internal bridge network using container hostnames:

```
vehicle_tracking  ──▶  rabbitmq          (hostname: rabbitmq)
transit_data      ──▶  rabbitmq          (hostname: rabbitmq)
transit_data      ──▶  mongodb           (hostname: mongodb)
api_gateway       ──▶  rabbitmq          (hostname: rabbitmq)
api_gateway       ──▶  mongodb           (hostname: mongodb)
api_gateway       ──▶  postgres          (hostname: postgres)
scheduler_service ──▶  transit_data      (hostname: transit_data, gRPC port 50051)
scheduler_service ──▶  postgres          (hostname: postgres)
scheduler_service ──▶  mongodb           (hostname: mongodb)
```

Service startup order is enforced by `depends_on` with `condition: service_healthy`. Each infrastructure service has a healthcheck that validates actual readiness, not just container start.

---

## GTFS-RT Feed Details

The Vehicle Tracking Service consumes [GTFS Realtime](https://gtfs.org/realtime/) Protocol Buffer feeds:

| Agency | Feed URL |
|--------|----------|
| TTC (Toronto Transit Commission) | `https://bustime.ttc.ca/gtfsrt/vehicles` |

The feed returns a `FeedMessage` protobuf containing `FeedEntity` objects, each wrapping a `VehiclePosition` with:
- `vehicle.id` — unique vehicle identifier
- `position.latitude` / `position.longitude` — GPS coordinates
- `position.speed` — meters per second
- `trip.route_id` — transit route (when available)
- `occupancy_status` — enum: EMPTY, MANY_SEATS, FEW_SEATS, STANDING, CRUSHED_STANDING, FULL

When the `trip` field is absent (common in TTC data), the service falls back to `vehicle.label` for route identification.
