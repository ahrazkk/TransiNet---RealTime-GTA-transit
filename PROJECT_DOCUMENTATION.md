# Public Transit Optimization & Tracking System

This document outlines the architecture, data flow, and components of the **Public Transit Optimization & Tracking System**. 

The system is designed as an enterprise-grade, event-driven microservices architecture that ingests real-time vehicle telemetry, archives historical data, performs machine learning (AI) predictions for route optimization, and broadcasts live updates to a modern Material Design React dashboard.

---

## 🏗️ High-Level Architecture

The project is divided into **four Python backend microservices**, **three databases/message brokers**, and **one React frontend**. All backend components are fully containerized using Docker Compose.

### Tech Stack
* **Backend:** Python 3.11, FastAPI, gRPC, Protocol Buffers, Pika (RabbitMQ), Scikit-Learn (AI), Pandas, Psycopg2, Motor.
* **Frontend:** React 18, Vite, Material-UI (MUI), React-Router-DOM, React-Leaflet / CARTO Maps.
* **Infrastructure:** Docker, Docker Compose, RabbitMQ, MongoDB, PostgreSQL.

---

## 🔌 Microservices Breakdown

### 1. Vehicle Tracking Service (The Simulator / Ingestion)
* **Role:** Simulates the real-world transit fleet (buses, trains).
* **Action:** Generates telemetry (latitude, longitude, speed, occupancy status, route ID).
* **Output:** Publishes these payloads into a **RabbitMQ** `transit_updates` queue at a high frequency.

### 2. Transit Data Service (The Data Lake)
* **Role:** The historian and internal data provider.
* **Action:** Consumes the live streams from RabbitMQ and permanently archives the raw telemetry into **MongoDB** for historical audits.
* **Output:** Hosts a **gRPC Subsystem Server**. When other internal microservices need data (e.g., "Give me the last 100 vehicle positions"), they query this service via incredibly fast gRPC channels.

### 3. Scheduler Service (The AI / ML Engine)
* **Role:** The brain of the operation.
* **Action:** Periodically requests recent vehicle movement data over **gRPC** from the Data Service.
* **Machine Learning:** Transforms the data into Pandas DataFrames and runs it through a **Scikit-Learn RandomForestRegressor**. It predicts route congestion, delays, and necessary re-routing.
* **Output:** Inserts the optimization recommendations securely into a highly structured **PostgreSQL** relational database.

### 4. API Gateway (The Frontend Bridge)
* **Role:** The edge server handling all client (browser) requests.
* **Action:** Connects to RabbitMQ to listen in on the live data stream. 
* **Output:** Opens a **FastAPI WebSocket** (`ws://localhost:8000/ws/tracking`) so the frontend can maintain a persistent, bidirectional connection for live dashboard updates. Also provides REST endpoints for historical fetching.

---

## 💻 Frontend Dashboard (React + Material-UI)

The UI is managed via Vite & React and styled under a high-end "Google AI Operations Center" design language using MUI's dark mode. 

* **App Shell (`App.jsx`):** Provides a persistent left-hand navigation drawer and top pulse-indicator bar.
* **Live Map (`Map.jsx`):** A Leaflet integration mapped with dark-mode CARTO styles. Markers subscribe directly to the API Gateway WebSocket and slide around the map in real-time. Statistics auto-calculate overloaded vehicles.
* **AI Trends (`Trends.jsx`):** Visualizes the predictions written by the Scheduler Service's RandomForest ML pipeline.
* **Historical Logs (`Historical.jsx`):** An MUI DataGrid querying the MongoDB data lake via the API Gateway REST proxy.
* **Administration (`Admin.jsx`):** A control center for toggling ML states, simulation generators, and verifying Postgres/Mongo/RabbitMQ connection integrity.

---

## 🌊 Data Flow Example (From Bus to Browser)

Here is a step-by-step example of how a single bus's movement navigates the entire cluster within split seconds:

1. **Generation:** 
   The *Vehicle Tracking Service* determines Bus #101 moved 5 meters forward and has a "STANDING ROOM ONLY" occupancy.
2. **Messaging:** 
   The service bundles this into JSON and fires it into **RabbitMQ**.
3. **Branch 1 - Archiving:** 
   The *Transit Data Service* pulls the message from RabbitMQ and saves `{bus: 101, lat: 40.7, lng: -74.0, time: 10:00AM}` into **MongoDB**.
4. **Branch 2 - AI Optimization:** 
   The *Scheduler Service* asks for recent data via **gRPC**. It feeds Bus 101's data into the **Scikit-Learn RandomForest** model. The model determines this route is going to bottleneck in 15 minutes. An alert is generated and saved to **PostgreSQL**.
5. **Branch 3 - Live UI Streaming:** 
   The *API Gateway* pulls the same message from RabbitMQ and instantly broadcasts it out over a **WebSocket**. 
6. **Rendering:** 
   Your browser's React *Map* component receives the WebSocket JSON, immediately updates the React State, and smooth-pans Bus #101's icon on the dark map, while flashing a warning icon because the occupancy is packed!

---

## 🚀 How to Run the Distributed System

Because the entire backend infrastructure is mapped in docker-compose, booting the 7-container cluster is incredibly simple:

### 1. Boot Backend Infrastructure
```bash
# In the root of the project
docker-compose up -d --build
```
*This spins up RabbitMQ, PostgreSQL, MongoDB, the Gateway, Tracker, Scheduler, and Data Services.*

### 2. Boot Frontend UI
```bash
cd Frontend/transit-app
npm install  # (If not already installed)
npm run dev
```

### 3. Access Limits
* **React Frontend Dashboard:** `http://localhost:5177` (or provided Vite port)
* **API Gateway (Swagger UI):** `http://localhost:8000/docs`
* **RabbitMQ Admin UI:** `http://localhost:15672` (guest / guest)
* **PostgreSQL Port:** `5432`
* **MongoDB Port:** `27017`

---

## ⚠️ Known Issues, Hardships & Troubleshooting History

Throughout the development and integration of the various microservices and the Vite frontend, several architectural backend-to-frontend UI data-pipeline integration bugs were found. If you are a new developer or AI taking over this codebase, **please read this section carefully** as it details the root causes of prior data flow / tracking failures.

### 1. The "Trafalgar/Oakville" Data Leak & Port 8000 Conflict
* **The Symptom:** The frontend UI (Historical Logs) was mysteriously showing "Trafalgar/Oakville" data instead of the live Toronto Transit Commission (TTC) data that the Docker backend was supposedly pulling.
* **The Root Cause:** A zombie local Python/Django mock server from an earlier prototype the user built was running natively in the background on Windows on port `127.0.0.1:8000` returning fake bus data. Concurrently, our new Docker API Gateway was running on `0.0.0.0:8000` pulling real TTC logic. The Vite Proxy (`vite.config.js`) was configured to route `/requests` to `127.0.0.1`, intercepting the Docker container entirely and hitting the old mock server.
* **The Current State / Fix:** The proxy configuration in `vite.config.js` was updated to target `http://localhost:8000` (which prioritizes Docker), but manual process termination (`Stop-Process -Id <pid>`) may be continually required if the user accidentally launches native python testing servers that grab port 8000 again.

### 2. Live Map Not Showing Buses (The San Francisco Bug)
* **The Symptom:** Even when the backend successfully streamed real TTC bus coordinates (e.g., `43.7, -79.42`) via WebSockets to the React frontend, the map appeared completely empty.
* **The Root Cause:** The `react-leaflet` `MapContainer` was originally hardcoded to open with `center={[37.7749, -122.4194]}` (San Francisco). Because Toronto is physically located thousands of miles away, the buses were correctly rendering underneath, but totally off-screen for the user!
* **The Current State / Fix:** The default load coordinates in `Map.jsx` were repointed to Toronto (`[43.7, -79.42]`).

### 3. WebSocket Schema & Coordinate Extraction Mismatch
* **The Symptom:** React was silently failing to populate the `vehicles` live tracking dictionary when receiving WebSocket updates, complaining about `undefined` coordinates in the Console.
* **The Root Cause:** There were two structural disconnects between the Python Microservice and React:
  1. Frontend expected a flat payload object from the WS, but the Gateway was actually broadcasting an array nested inside an event wrapper: `{ "type": "live_update", "vehicles": [{...}] }`.
  2. Frontend expected `vehicle.latitude`, but the `gtfs-realtime-bindings` protobuf conversion was actually translating the GTFS payload to nested keys like `vehicle.coordinates.latitude`.
* **The Current State / Fix:** `Map.jsx` was rewritten to deeply unpack `data.vehicles` and access coordinates using optional chaining `vehicle.coordinates?.latitude`.

### 4. Occupancy Status UI Crashing (String vs. Int Enum)
* **The Symptom:** The `.includes()` function in `Historical.jsx` crashed the Vite UI dev server completely when trying to assign warning colors for crowded buses.
* **The Root Cause:** The TTC GTFS stream sometimes outputs occupancy statuses as String Enums (e.g., `"STANDING_ROOM_ONLY"`), but normally defaults to raw integer ID markers (e.g., `0`, `1`, `5`). React called `.includes()` directly on an Integer which raises a Fatal Type Error.
* **The Current State / Fix:** We patched a local safety validation parsing rule in `Historical.jsx` to forcefully convert `occupancy_status` inputs to heavily-casted Javascript `String()` values before conditional formatting, checking against both the word inputs AND strings of the number inputs (`"0"`, `"1"`).

### 5. Persistent Live Data Flaking & WSS Drops
* **The Symptom:** WebSockets often refuse to connect outright, or the UI tracking map will spin without population, even though the REST APIs (like Historical.jsx) work perfectly and populate real data.
* **Current State:** Due to local Windows constraints, competing Node background scripts, and Docker bridge interference, pure WebSockets directly to `ws://localhost:8000/api/ws/live` are structurally brittle on the local host. Sometimes the pipeline randomly drops.

---
**CRITICAL ADVICE TO NEXT AI AGENT OR DEVELOPER:** 
If the user complains that "Data is wrong", "Trafalgar is showing up instead of Toronto", or "The live tracking Map doesn't show any buses!", **always assume port 8000 is locally compromised**. 

Before editing React or destroying Backend Code, immediately run `netstat -ano | findstr 8000` via Windows Powershell to identify lingering native Python instances stealing the FastAPI proxy loop instead of Docker!
