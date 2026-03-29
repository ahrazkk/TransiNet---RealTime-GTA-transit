# 🚍 Public Transit Optimization & Tracking System (TransitNET)
### COE892 Final Project - Comprehensive Technical Overview

## 📖 Project Journey: From Report to Reality

In our initial project report and planning phase, we set out to solve a common urban problem: public transit systems suffer from unpredictable delays, overcrowding, and inefficient fleet dispatching. To tackle this, we initially proposed a conceptual architecture that could predict bus crowding and delays to optimize dispatching dynamically. 

To bridge the gap between our theoretical report and a fully functional MVP, we scaled the project from a simple monolithic mockup into a **deeply distributed, event-driven microservices architecture**. As development progressed, we recognized that handling high-frequency live data required robust streaming tools, which led to the introduction of **RabbitMQ** and **Docker**. We also pivoted from generating basic randomized mock data to actually ingesting the **live Toronto Transit Commission (TTC) Real-Time GTFS stream**, bringing our theoretical AI models directly into the real world.

---

## 🏗️ System Architecture & Connectivity

We have orchestrated a 7-container microservice cluster. Below is a map of how the data flows from a physical bus in reality, all the way to the end user's dashboard.

```mermaid
graph TD
    subgraph "External World"
        TTC[TTC Real-Time GTFS Feed]
    end

    subgraph "TransitNET Docker Container Network"
        Tracker[Vehicle Tracking Service]
        RMQ((RabbitMQ Message Broker))
        Gateway[FastAPI Gateway]
        DataLake[Transit Data Service]
        Mongo[(MongoDB NoSQL Lake)]
        AI[Scheduler / AI Service]
        Postgres[(PostgreSQL Relational DB)]
    end

    subgraph "End User"
        React[React + Vite 3D Dashboard]
    end

    %% Data Flow Logic
    TTC -- "Polls Live GPS/Occupancy" --> Tracker
    Tracker -- "Publishes JSON" --> RMQ
    RMQ -- "Consumes Stream" --> Gateway
    Gateway -- "WebSockets" --> React
    RMQ -- "Consumes Stream" --> DataLake
    DataLake -- "Archives Telemetry" --> Mongo
    AI -- "gRPC Fast Fetch" --> DataLake
    AI -- "Scikit-Learn ML Predictions" --> Postgres
    React -- "REST APIs" --> Gateway
    Gateway -- "Queries History" --> Mongo
```

---

## 🐋 The "Docker Stuff": How It All Works Together

In modern cloud engineering, running applications natively on your host machine (installing Python, configuring MongoDB manually, installing Postgres drivers) is prone to errors, port conflicts, and version mismatches.

We solved this using **Docker and Docker Compose**. 
By writing a `docker-compose.yml` file, we encapsulated every single service into its own isolated mini-computer (a container). 

* **The Internal Network:** Docker creates a private Virtual Local Area Network (VLAN). This means our API Gateway doesn't have to know the hard IP address of the database. It simply connects to the hostname `transit_rabbitmq` or `transit_mongodb`, and Docker's internal DNS dynamically routes the connection perfectly every time.
* **Port Mapping:** We mapped the internal container ports to your localhost so the React frontend can talk to the Gateway externally on port `8000`. 
* **Zero Config:** Thanks to this setup, anyone can pull our code, type `docker-compose up -d --build`, and the system automatically pulls the exact operating systems and libraries needed to spin up the entire cluster within seconds. 

---

## 🐇 RabbitMQ: The Nervous System

**Why did we use RabbitMQ?** 
In a traditional monolithic app, when a bus updates its location, the tracker writes it directly to the database. If thousands of buses ping at once, the database locks up and the whole application crashes. 

We used RabbitMQ to implement the **Publisher/Subscriber (Pub/Sub) pattern**:
1. **The Publisher:** Our `vehicle_tracking_service` pulls data from the TTC, generates a JSON payload, and instantly "fires and forgets" it into the RabbitMQ `vehicle_updates` queue. 
2. **The Subscribers:** We have two independent systems listening to this queue simultaneously:
    * The **Transit Data Service** takes the message and cleanly archives it into MongoDB.
    * The **API Gateway** takes the same message and broadcasts it out immediately to the user's React map.

*The Brilliance:* If MongoDB slows down or crashes, the system doesn't break. RabbitMQ will safely buffer the messages in memory until MongoDB is ready to catch up. This completely decouples our data ingestion from our data processing.

---

## 🧠 Machine Learning & Data Flow: An Example Scenario

Let's follow the journey of a single bus to understand how the AI Scheduler and gRPC integrations complete our project requirements.

1. **The Broadcast:** TTC Bus #47 running out of Lansdowne station pings its GPS.
2. **Ingestion:** Our Tracker pulls the payload: `lat: 43.6`, `lng: -79.4`, `occupancy: STANDING_ROOM_ONLY`.
3. **The Split:** The JSON hits RabbitMQ. Within milliseconds, the Gateway receives it and shoots it through a **WebSocket** to the React UI, causing the physical bus icon on your screen to slide smoothly down the Leaflet map and flash a warning label for being crowded. 
4. **The Archive:** Simultaneously, the Data Service writes this ping into the MongoDB `historical_telemetry` document store.
5. **The AI Prediction (Scheduler):** 
   * Every few minutes, our `scheduler_service` wakes up. 
   * It needs the last 30 days of data to make an AI prediction, but pulling 10,000 JSON records over basic HTTP is too slow. 
   * Instead, it connects to the Data Service over **gRPC (Protocol Buffers)**. This is a highly compressed binary stream that transfers thousands of records instantly.
   * The Scheduler feeds these records into a **Scikit-Learn RandomForest** AI pipeline to detect crowding trends. 
   * It predicts this route is likely to face a 10-minute delay and require extra dispatch buses, subsequently saving this formal recommendation into the highly structured **PostgreSQL** relational database.

---

## 🚀 Quick Start Guide (Zero Config)

### Prerequisites:
1. **[Docker Desktop](https://www.docker.com/products/docker-desktop/)** installed and running.
2. **[Node.js](https://nodejs.org/)** (v18+) for the React app.

### Step 1: Start the Backend Cluster (The Magic Step)
Simply open a terminal in the root of the project and run:
```bash
docker-compose up -d --build
```
*This spins up RabbitMQ, PostgreSQL, MongoDB, the TTC Telemetry Tracker, the AI Scheduler, and the API Gateway automatically!*

### Step 2: Start the Frontend UI
Open a second terminal:
```bash
cd Frontend/transit-app
npm install
npm run dev
```

### Step 3: View the App
Open your browser to `http://localhost:5179` (or the URL Vite provides). Explore the 3D-styled UI, the live TTC tracking map, and the real-time telemetry logs.

---

## ⚠️ Troubleshooting
If you do not see live buses moving on the map, or the Historical Logs mention "Trafalgar" instead of Toronto:
* Ensure you do **not** have an older native Python Django mock-server running locally blocking port `8000`. The Docker API Gateway must own `localhost:8000` to stream real TTC data. 
* *Fix:* Check Windows processes with `netstat -ano | findstr 8000` or Linux/Mac using `lsof -i :8000` and kill the rogue process.

