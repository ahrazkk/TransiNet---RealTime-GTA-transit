# Microservices Architecture & Implementation Plan
*Distributed Public Transit Optimization & Tracking System*

## 1. Why Are We Using These Technologies? (The "Point")

In a distributed cloud computing course (COE892), the goal is to build a system that can handle massive scale and avoid single points of failure. Here is exactly why your report chose these tools and why your professor wants to see them:

### What is the point of RabbitMQ? (Asynchronous Buffering)
- **The Problem:** In the real world, if 5,000 buses send their GPS coordinates every 1 second, a traditional database API will crash trying to process 5,000 requests per second simultaneously.
- **The Solution:** RabbitMQ acts as a "shock absorber" (Message Queue). The buses (IoT simulators) instantly drop their location payloads into RabbitMQ and keep driving. RabbitMQ holds these messages safely in a line.
- **How it works here:** The Vehicle Tracking Service pulls live TTC data and publishes it to RabbitMQ. The Transit Data Service slowly and safely consumes these messages at its own pace to save them into MongoDB, ensuring the system never crashes during a traffic spike.

### What is the point of gRPC? (High-Speed Synchronous Comm)
- **The Problem:** When microservices talk to each other using standard REST APIs (JSON over HTTP), it is heavy, requires parsing, and adds latency. Over hundreds of internal requests, this slows down the system.
- **The Solution:** gRPC (Google Remote Procedure Call) uses **Protocol Buffers** (binary data). It is significantly faster, lightweight, and strictly typed.
- **How it works here:** When the Operator clicks "Optimize Schedules", the **Scheduler Service** needs massive amounts of historical ridership data instantly to run its prediction algorithms. Instead of making a slow REST request to the **Transit Data Service**, it makes a lightning-fast gRPC call. 

### What is Polyglot Persistence? (MongoDB + PostgreSQL)
- **MongoDB (NoSQL):** Best for storing millions of unstructured, rapidly incoming GPS coordinates and passenger counts. Fast writes.
- **PostgreSQL (Relational):** Best for strict, tabular data where relationships matter (e.g., Routes, Stops, Timetables) and where ACID compliance ensures an operator doesn't corrupt a schedule.

---

## 2. The Microservices Breakdown

We will split your current Django monolith into three independent, lightweight Python services, wrapped behind an API Gateway.

1. **API Gateway (Nginx or Express):**
   - The single entry point for the React Frontend.
   - Routes `/api/tracking` to Tracking Service, `/api/schedules` to Scheduler Service.
2. **Vehicle Tracking Service (The IoT Simulator):**
   - Fetches the TTC GTFS-realtime feed.
   - Transforms the data and publishes GPS coordinates to **RabbitMQ**.
   - Maintains a WebSocket connection with the Frontend Map for live moving buses.
3. **Transit Data Service (The Analytics Engine):**
   - Listens to **RabbitMQ** and writes the GPS/Passenger data into **MongoDB**.
   - Exposes REST APIs for the Commuter Historical/Trends dashboards.
   - Runs a **gRPC Server** waiting to provide bulk historical data to the Scheduler.
4. **Scheduler Service (The Optimizer):**
   - Manages schedules and routes in **PostgreSQL**.
   - Runs the OLS Prediction/Optimization algorithm.
   - Acts as a **gRPC Client** to request historical data from the Transit Data Service when optimization is triggered.

---

## 3. Step-by-Step Implementation Plan

### Phase 1: Database Setup & Data Strategy
1. Remove Firebase dependencies.
2. Spin up local Docker instances of **MongoDB**, **PostgreSQL**, and **RabbitMQ**.
3. **Data Ingestion Setup:**
   - **PostgreSQL (Static):** Load *TTC Ridership & Schedule* data here. This provides the rigid, ACID-compliant baseline routes.
   - **MongoDB (Real-Time IoT):** Connect the *MiWay GTFS Real-Time Feed* instead of standard TTC BusTime because MiWay includes live **passenger crowding data**. This becomes the NoSQL telemetry stream.

### Phase 2: The RabbitMQ Telemetry Pipeline (Vehicle Tracking)
1. Create the **Vehicle Tracking Service** folder. 
2. Write a script that hits the *MiWay GTFS* endpoint, parses the GPS + passenger occupancy payload, and drops it into **RabbitMQ**.
3. Create the **Transit Data Service** and write a consumer that listens to the RabbitMQ queue and saves the incoming data into MongoDB to handle data spikes.

### Phase 3: The gRPC Bridge
1. Define a `.proto` file (Protocol Buffers) defining the data structure for historical ridership requests.
2. Compile the `.proto` file to generate Python `_pb2.py` files.
3. Add a gRPC server to the Transit Data Service.
4. Create the **Scheduler Service**, connect it to PostgreSQL.
5. **Optimization Trigger:** The Scheduler Service uses the gRPC client to ask the Transit Data service for the latest MiWay crowding data. If a rule triggers (e.g. occupancy > "Standing Room Only"), it instantly updates the schedule in PostgreSQL and pushes an alert.

### Phase 4: The Gateway & WebSockets
1. Setup a simple API Gateway (using Nginx config or a lightweight Node.js proxy) to route frontend HTTP requests to the respective Python microservices.
2. Upgrade the Frontend's map polling to use WebSockets natively connected to the Tracking service for seamless UI updates.

### Phase 6: AI & Machine Learning Integration (The Edge)
Currently, predictions are handled by a basic OLS (Ordinary Least Squares) mathematical equation on historical data. To meet the "Future Work" AI goals:
1. **The Data:** We will use the deep historical dataset inside MongoDB (years/months of previous crowding/delay data) as our training features.
2. **The ML Model:** Upgrade the Scheduler Service to use `scikit-learn` or `TensorFlow`. We will implement a Time-Series forecasting model (like ARIMA or an LSTM Neural Network) to predict delays and ridership peaks *before* they happen.
3. **The Workflow:** The ML model will analyze daily weather and historical ridership, predict a surge at 5 PM on a specific route, and pre-emptively adjust the PostgreSQL schedule to dispatch more vehicles before the MiWay IoT sensors even trigger an alert.