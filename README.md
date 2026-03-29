# TransitNET — Public Transit Optimization & Tracking System

**Real-time vehicle tracking and ML-powered schedule optimization for public transit networks.**

Built as a distributed, event-driven microservices system that ingests live GTFS-RT feeds from the Toronto Transit Commission (TTC), streams vehicle positions to a 3D interactive dashboard, and uses machine learning to predict crowding and recommend dispatch adjustments.

---

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [System Data Flow](#system-data-flow)
- [Project Structure](#project-structure)
- [Backend Services](#backend-services)
- [Frontend Dashboard](#frontend-dashboard)
- [Infrastructure](#infrastructure)
- [Quick Start](#quick-start)
- [Accessing the System](#accessing-the-system)
- [Troubleshooting](#troubleshooting)

---

## Architecture Overview

The system runs as a **7-container Docker cluster**: 4 Python microservices + 3 infrastructure services, with a React frontend connecting via REST and WebSocket.

```mermaid
graph TB
    subgraph External["External Data Source"]
        TTC["TTC GTFS-RT Feed\n(Live GPS, Occupancy, Routes)"]
    end

    subgraph Docker["Docker Container Network"]
        direction TB

        VTS["Vehicle Tracking Service\nGTFS-RT Ingestion"]
        RMQ[("RabbitMQ\nMessage Broker\nqueue: vehicle_updates")]

        subgraph Consumers["Message Consumers"]
            TDS["Transit Data Service\nRabbitMQ Consumer\nMongoDB Writer\ngRPC Server :50051"]
            GW["API Gateway\n(FastAPI :8000)\nREST + WebSocket"]
        end

        subgraph Databases["Data Stores"]
            MONGO[("MongoDB\nTelemetry Archive\nlive_vehicles\nhistorical_telemetry")]
            PG[("PostgreSQL\nML Predictions\nDispatch Schedules")]
        end

        SCHED["Scheduler Service\ngRPC Client\nRandomForest ML\nDispatch Optimizer"]
    end

    subgraph Frontend["Frontend (Browser)"]
        REACT["React 19 + Vite + MUI\ndeck.gl + MapLibre GL\n3D Dark Dashboard"]
    end

    TTC -- "polls every 10s" --> VTS
    VTS -- "publishes JSON" --> RMQ
    RMQ -- "consumes" --> TDS
    RMQ -- "consumes" --> GW
    TDS -- "writes" --> MONGO
    GW -- "queries history" --> MONGO
    GW -- "queries predictions" --> PG
    SCHED -- "gRPC bulk fetch" --> TDS
    SCHED -- "queries active routes" --> MONGO
    SCHED -- "writes predictions" --> PG
    GW -- "REST + WebSocket" --> REACT
    REACT -- "HTTP requests" --> GW

    style TTC fill:#1e40af,stroke:#3b82f6,color:#fff
    style VTS fill:#065f46,stroke:#10b981,color:#fff
    style RMQ fill:#92400e,stroke:#f59e0b,color:#fff
    style TDS fill:#065f46,stroke:#10b981,color:#fff
    style GW fill:#7c2d12,stroke:#f97316,color:#fff
    style SCHED fill:#581c87,stroke:#a855f7,color:#fff
    style MONGO fill:#164e63,stroke:#22d3ee,color:#fff
    style PG fill:#164e63,stroke:#22d3ee,color:#fff
    style REACT fill:#1e1b4b,stroke:#818cf8,color:#fff
```

---

## System Data Flow

Step-by-step journey of a single bus update — from a physical vehicle on the road to the user's screen:

```mermaid
flowchart TD
    BUS["TTC Bus #4712\nbroadcasts GPS via GTFS-RT"]
    VTS["Vehicle Tracking Service\n1. Polls feed, parses protobuf\n2. Extracts: ID, lat/lng, route, occupancy\n3. Publishes JSON to RabbitMQ"]

    BUS --> VTS
    VTS --> SPLIT{{"RabbitMQ distributes\nto all consumers"}}

    SPLIT --> A["BRANCH A\nArchive"]
    SPLIT --> B["BRANCH B\nML Engine"]
    SPLIT --> C["BRANCH C\nLive Stream"]

    A --> A1["Transit Data Service\nwrites to MongoDB"]
    A1 --> A2[("MongoDB\nhistorical_telemetry")]

    B --> B1["Scheduler Service\nfetches bulk data via gRPC"]
    B1 --> B2["RandomForest ML\npredicts occupancy trends"]
    B2 --> B3[("PostgreSQL\npredictions + dispatch recs")]

    C --> C1["API Gateway\nbroadcasts via WebSocket"]
    C1 --> C2["React Dashboard\nrenders glowing dot on\n3D dark map in <100ms"]

    style BUS fill:#1e40af,stroke:#3b82f6,color:#fff
    style VTS fill:#065f46,stroke:#10b981,color:#fff
    style SPLIT fill:#92400e,stroke:#f59e0b,color:#fff
    style A fill:#0f766e,stroke:#14b8a6,color:#fff
    style B fill:#581c87,stroke:#a855f7,color:#fff
    style C fill:#7c2d12,stroke:#f97316,color:#fff
    style A1 fill:#065f46,stroke:#10b981,color:#fff
    style A2 fill:#164e63,stroke:#22d3ee,color:#fff
    style B1 fill:#581c87,stroke:#a855f7,color:#fff
    style B2 fill:#581c87,stroke:#a855f7,color:#fff
    style B3 fill:#164e63,stroke:#22d3ee,color:#fff
    style C1 fill:#7c2d12,stroke:#f97316,color:#fff
    style C2 fill:#1e1b4b,stroke:#818cf8,color:#fff
```

**Branch A — Archiving:** Every vehicle position is persisted to MongoDB with compound indexes on `(vehicle_id, agency)` for fast retrieval.

**Branch B — ML Prediction:** The Scheduler periodically queries the Data Service over gRPC (binary protobuf — much faster than REST for bulk data), feeds historical records into a `RandomForestRegressor`, and writes crowding predictions and dispatch recommendations to PostgreSQL.

**Branch C — Live Streaming:** The API Gateway pushes vehicle updates through a WebSocket. The React frontend receives them and renders glowing vehicle dots on a 3D-pitched dark map in real-time.

---

## Docker Networking & Service Dependencies

```mermaid
flowchart LR
    subgraph Infra["Infrastructure (start first, healthchecked)"]
        RMQ[("RabbitMQ\n:5672 / :15672")]
        MONGO[("MongoDB\n:27017")]
        PG[("PostgreSQL\n:5432")]
    end

    subgraph Services["Application Services (start after infra healthy)"]
        VTS["Vehicle Tracking\nService"]
        TDS["Transit Data\nService :50051"]
        SCHED["Scheduler\nService"]
        GW["API Gateway\n:8000"]
    end

    BROWSER["Browser\n:5173"]

    RMQ -. "healthy?" .-> VTS
    RMQ -. "healthy?" .-> TDS
    MONGO -. "healthy?" .-> TDS
    MONGO -. "healthy?" .-> GW
    TDS -. "started?" .-> SCHED
    PG -. "healthy?" .-> SCHED

    VTS -- "AMQP publish" --> RMQ
    TDS -- "AMQP consume" --> RMQ
    TDS -- "read/write" --> MONGO
    GW -- "AMQP consume" --> RMQ
    GW -- "query" --> MONGO
    GW -- "query" --> PG
    SCHED -- "gRPC :50051" --> TDS
    SCHED -- "query routes" --> MONGO
    SCHED -- "write predictions" --> PG
    BROWSER -- "REST + WS :8000" --> GW

    style RMQ fill:#92400e,stroke:#f59e0b,color:#fff
    style MONGO fill:#164e63,stroke:#22d3ee,color:#fff
    style PG fill:#164e63,stroke:#22d3ee,color:#fff
    style VTS fill:#065f46,stroke:#10b981,color:#fff
    style TDS fill:#065f46,stroke:#10b981,color:#fff
    style SCHED fill:#581c87,stroke:#a855f7,color:#fff
    style GW fill:#7c2d12,stroke:#f97316,color:#fff
    style BROWSER fill:#1e1b4b,stroke:#818cf8,color:#fff
```

Dashed lines = startup dependency (Docker `depends_on` with `condition: service_healthy`).
Solid lines = runtime communication protocol.

---

## Project Structure

```
TransitNET/
│
├── Frontend/transit-app/          # React frontend application
│   ├── src/
│   │   ├── App.jsx                # Root layout: dark MUI theme, sidebar navigation
│   │   ├── main.jsx               # Entry point, font loading, router setup
│   │   ├── index.css              # Global CSS variables (dark palette, typography)
│   │   ├── pages/
│   │   │   ├── Landing.jsx        # Home page with system overview and stats
│   │   │   ├── Map.jsx            # 3D live tracking map (deck.gl + MapLibre GL)
│   │   │   ├── Historical.jsx     # Paginated telemetry log table with charts
│   │   │   ├── Trends.jsx         # ML prediction visualizations and dispatch recs
│   │   │   ├── RouteExplorer.jsx  # Per-route analytics with shape overlay
│   │   │   ├── Compare.jsx        # Side-by-side route comparison tool
│   │   │   ├── Analytics.jsx      # System-wide analytics dashboard
│   │   │   └── Admin.jsx          # Infrastructure health and system controls
│   │   ├── hooks/
│   │   │   └── useWebSocket.js    # Auto-reconnecting WebSocket hook with backoff
│   │   └── requests/
│   │       └── requests.js        # API client (REST endpoints)
│   ├── vite.config.js             # Dev server config with API proxy to port 8000
│   └── package.json               # Dependencies: React 19, MUI 7, deck.gl, MapLibre
│
├── api_gateway/                   # FastAPI edge server (port 8000)
│   ├── main.py                    # REST + WebSocket endpoints, RabbitMQ consumer
│   ├── Dockerfile
│   └── requirements.txt
│
├── vehicle_tracking_service/      # GTFS-RT feed ingestion service
│   ├── main.py                    # Polls TTC feed, publishes to RabbitMQ
│   ├── Dockerfile
│   └── requirements.txt
│
├── transit_data_service/          # Data lake + gRPC server
│   ├── main.py                    # RabbitMQ consumer, MongoDB writer
│   ├── grpc_server.py             # gRPC endpoint for bulk historical queries
│   ├── transit_pb2.py             # Generated protobuf Python bindings
│   ├── transit_pb2_grpc.py        # Generated gRPC service stubs
│   ├── Dockerfile
│   └── requirements.txt
│
├── scheduler_service/             # ML prediction + dispatch optimizer
│   ├── main.py                    # gRPC client, RandomForest pipeline, PostgreSQL writer
│   ├── transit_pb2.py             # Generated protobuf Python bindings
│   ├── transit_pb2_grpc.py        # Generated gRPC service stubs
│   ├── Dockerfile
│   └── requirements.txt
│
├── protos/
│   └── transit.proto              # gRPC service definition (TransitData interface)
│
├── docker-compose.yml             # Full 7-container orchestration with healthchecks
├── .env.example                   # Environment variable template
├── PROJECT_DOCUMENTATION.md       # Extended technical documentation
├── LICENSE
└── README.md                      # This file
```

---

## Backend Services

### Vehicle Tracking Service

| | |
|---|---|
| **Purpose** | Ingest real-time vehicle positions from external transit feeds |
| **Data Source** | [TTC GTFS-RT Feed](https://bustime.ttc.ca/gtfsrt/vehicles) — Protocol Buffers over HTTP |
| **Output** | Publishes JSON to RabbitMQ `vehicle_updates` queue |
| **Poll Rate** | Every 10 seconds |

Extracts from each vehicle update: `vehicle_id`, `latitude`, `longitude`, `speed`, `route_id`, `occupancy_status`, `agency`, and `timestamp`. Falls back to `vehicle.label` when the TTC feed omits the `trip` field for route identification.

### Transit Data Service

| | |
|---|---|
| **Purpose** | Persist telemetry and serve bulk data to internal services |
| **Input** | Consumes from RabbitMQ `vehicle_updates` queue |
| **Storage** | MongoDB — `live_vehicles` (latest state) + `historical_telemetry` (full archive) |
| **Internal API** | gRPC server on port 50051 |

Uses compound upsert key `(vehicle_id, agency)` to maintain one live record per vehicle while appending every update to the historical collection. The gRPC server implements `GetHistoricalData(route_id, days_back)` for fast binary-serialized bulk queries.

### Scheduler Service (ML Engine)

| | |
|---|---|
| **Purpose** | Predict crowding trends and generate dispatch recommendations |
| **Input** | Historical telemetry via gRPC from Transit Data Service |
| **ML Model** | Scikit-Learn `RandomForestRegressor` |
| **Output** | Predictions and dispatch schedules written to PostgreSQL |

Dynamically queries MongoDB for the top 10 most active routes. For each route, it fetches historical data over gRPC, engineers features (hour-of-day, day-of-week, rolling averages), trains a RandomForest model, and predicts future occupancy levels. Recommendations are classified as `increase_frequency`, `normal`, or `reduce_frequency`.

### API Gateway

| | |
|---|---|
| **Purpose** | Single entry point for the frontend — REST APIs + WebSocket |
| **Port** | 8000 |
| **REST Endpoints** | `/api/historical/`, `/api/predictions/`, `/api/health/`, `/api/stats/` |
| **WebSocket** | `/api/ws/live` — streams vehicle updates in real-time |

Consumes from RabbitMQ and broadcasts to all connected WebSocket clients. REST endpoints query MongoDB (historical data) and PostgreSQL (ML predictions) with pagination and filtering support. The `/api/health/` endpoint reports connectivity status for all three infrastructure services.

---

## Frontend Dashboard

Built with **React 19 + Vite + Material UI 7** using a dark theme with sharp geometric edges.

```mermaid
graph LR
    subgraph Pages["Frontend Pages"]
        LAND["Landing\nSystem overview\nstats + map preview"]
        MAP["Live Map\n3D deck.gl + MapLibre\nWebSocket streaming"]
        HIST["Historical\nPaginated telemetry\narea charts"]
        TREND["Trends\nML predictions\ndispatch recs"]
        ROUTE["Route Explorer\nPer-route analytics\nshape overlay"]
        COMP["Compare\nSide-by-side\nroute comparison"]
        ANAL["Analytics\nAggregate system\nperformance"]
        ADM["Admin\nInfra health\nservice controls"]
    end

    subgraph DataSources["Data Sources"]
        WS["WebSocket\n/api/ws/live"]
        REST["REST API\n/api/*"]
    end

    MAP --> WS
    LAND --> REST
    HIST --> REST
    TREND --> REST
    ROUTE --> REST
    COMP --> REST
    ANAL --> REST
    ADM --> REST

    style MAP fill:#1e40af,stroke:#3b82f6,color:#fff
    style WS fill:#7c2d12,stroke:#f97316,color:#fff
    style REST fill:#065f46,stroke:#10b981,color:#fff
```

**Key frontend libraries:** `deck.gl` (WebGL map layers), `react-map-gl` + `maplibre-gl` (3D base map), `recharts` (data visualization), `framer-motion` (animations), `@fontsource/inter` + `@fontsource/jetbrains-mono` (typography).

---

## Infrastructure

All infrastructure runs in Docker with healthchecks and dependency ordering.

```mermaid
graph TD
    subgraph Ports["Exposed Ports"]
        direction LR
        P1["5672 — RabbitMQ AMQP"]
        P2["15672 — RabbitMQ UI"]
        P3["27017 — MongoDB"]
        P4["5432 — PostgreSQL"]
        P5["8000 — API Gateway"]
        P6["50051 — gRPC (internal)"]
    end

    style P1 fill:#92400e,stroke:#f59e0b,color:#fff
    style P2 fill:#92400e,stroke:#f59e0b,color:#fff
    style P3 fill:#164e63,stroke:#22d3ee,color:#fff
    style P4 fill:#164e63,stroke:#22d3ee,color:#fff
    style P5 fill:#7c2d12,stroke:#f97316,color:#fff
    style P6 fill:#065f46,stroke:#10b981,color:#fff
```

**Why two databases?**
- **MongoDB** stores high-volume, semi-structured telemetry — hundreds of thousands of records with flexible schemas. Ideal for time-series vehicle data.
- **PostgreSQL** stores structured ML predictions and dispatch schedules — relational data with ACID guarantees for schedule integrity.

**Why RabbitMQ?**
Decouples ingestion from processing. If MongoDB slows down or the Scheduler is busy training, RabbitMQ buffers messages in memory. No data is lost and no service blocks another.

---

## Quick Start

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running
- [Node.js](https://nodejs.org/) v18+ for the frontend

### 1. Start the backend cluster

```bash
docker-compose up -d --build
```

This launches all 7 containers. RabbitMQ, MongoDB, and PostgreSQL start first (healthchecked), then the application services connect automatically with retry logic.

### 2. Start the frontend

```bash
cd Frontend/transit-app
npm install
npm run dev
```

### 3. Open the dashboard

Navigate to the URL Vite displays (typically `http://localhost:5173`). The live map will begin populating with TTC vehicles within ~15 seconds as the tracking service connects to the GTFS-RT feed.

---

## Accessing the System

| Interface | URL |
|---|---|
| Frontend Dashboard | `http://localhost:5173` |
| API Gateway (Swagger) | `http://localhost:8000/docs` |
| RabbitMQ Management | `http://localhost:15672` |

---

## Troubleshooting

**No vehicles on the map?**
1. Check that Docker containers are running: `docker-compose ps`
2. Ensure port 8000 is not occupied by another process: `netstat -ano | findstr 8000`
3. Check tracking service logs: `docker logs transit_tracking_service --tail 20`

**WebSocket disconnects?**
The frontend auto-reconnects with exponential backoff (max 30s). If the status shows "OFFLINE", restart the API Gateway: `docker-compose restart api_gateway`

**Predictions tab is empty?**
The Scheduler runs on a periodic cycle. It may take a few minutes after first boot to accumulate enough historical data to generate predictions. Check its logs: `docker logs transit_scheduler_service --tail 20`
