# Public Transit Optimization & Tracking System (TransitNET)
### COE892 Final Project

TransitNET is an enterprise-grade, event-driven microservices architecture designed to ingest real-time public transit telemetry (such as the TTC GTFS streams), archive the data, perform machine learning optimization to predict bus crowding and delays, and stream this data to a highly interactive 3D-styled React user interface.

## ?? Quick Start (Zero Config)

We designed this repository so that **anyone can pull the code and run the entire highly-complex backend locally in one command**, without needing to install PostgreSQL, MongoDB, or message brokers natively!

### Prerequisites:
1. **[Docker Desktop](https://www.docker.com/products/docker-desktop/)** installed and running.
2. **[Node.js](https://nodejs.org/)** (v18+) installed for the React Frontend.

### Step 1: Start the Backend Cluster (The Magic Step)
Simply open a terminal in the root of the project and run:
\\\ash
docker-compose up -d --build
\\\
*This single command automatically pulls and orchestrates:*
* A **RabbitMQ** Message Broker container.
* A **MongoDB** NoSQL Database container (for the raw data lake).
* A **PostgreSQL** Relational Database container (for AI schedule optimization).
* The **Vehicle Tracking Python Service** (pulls live TTC data and dumps to RabbitMQ).
* The **Transit Data Python Service** (archives data from RabbitMQ to MongoDB).
* The **Scheduler Python Service** (runs Scikit-Learn RandomForest AI on the data).
* The **FastAPI Gateway** (Creates WebSockets on port 8000 to stream data to your browser!).

### Step 2: Start the Frontend UI
Open a second terminal, navigate into the frontend framework, and start Vite:
\\\ash
cd Frontend/transit-app
npm install
npm run dev
\\\

### Step 3: View the App
Open your browser and navigate to the URL provided by Vite (usually http://localhost:5173 or http://localhost:5179). You will see the new futuristic 3D Landing Page, the Live TTC Tracking Map, AI Route Predictions, and Historical Data logs streaming live.

---

## ??? Architecture Overview

For a highly detailed technical breakdown of inner-service communication (like our fast gRPC channels and the React WebSocket payload schemas), please refer to the deep-dive:
?? **[PROJECT_DOCUMENTATION.md](./PROJECT_DOCUMENTATION.md)**

* **Vehicle Tracking Service:** Ingests live GTFS (Global Transit Feed Specification) data from Toronto Transit Commission's servers.
* **Transit Data Service:** Saves the firehose GTFS stream into MongoDB for historical data retention and hosts a fast gRPC server to deliver this history to other internal microservices.
* **Scheduler Service:** Requests telemetry via gRPC, builds Pandas dataframes, and makes delay/occupancy predictions using a Scikit-Learn RandomForest pipeline, saving the answers to PostgreSQL.
* **API Gateway:** The edge router. Exposes REST APIs (/api/historical/) and WebSockets (/api/ws/live) to the React client.
* **Frontend:** A React 18 / Material UI client application utilizing Leaflet/CARTO maps and Framer-Motion for an elegant 3D experience. 

## ?? Troubleshooting
If you do not see live buses moving on the map, or the Historical Logs mention "Trafalgar" instead of Toronto:
* Make sure you do **not** have an older native Python mock-server running locally blocking port 8000. The Docker API Gateway must own localhost:8000. You can check this by running 
etstat -ano | findstr 8000 on Windows or lsof -i :8000 on Mac/Linux.
