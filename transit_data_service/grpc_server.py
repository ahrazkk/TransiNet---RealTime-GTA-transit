import grpc
from concurrent import futures
import os
import sys

# Ensure Python can find the generated gRPC files in the same directory
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import transit_pb2
import transit_pb2_grpc
from pymongo import MongoClient

# Database Connection (from Phase 1)
MONGO_URI = os.getenv('MONGO_URI', 'mongodb://mongo_admin:secretpassword@localhost:27017/')
mongo_client = MongoClient(MONGO_URI)
db = mongo_client['transit_db']
history_collection = db['historical_telemetry']

class TransitDataServicer(transit_pb2_grpc.TransitDataServicer):
    def GetHistoricalData(self, request, context):
        print(f"[gRPC SERVER] Request received from Scheduler Service for Route: '{request.route_id}'")
        
        # Build query for MongoDB based on the incoming gRPC request
        query = {}
        if request.route_id:
            query["route_id"] = request.route_id
            
        # Execute rapid NoSQL query (limit 150 just for demo purposes)
        cursor = history_collection.find(query).limit(150)
        
        records = []
        for doc in cursor:
            records.append(
                transit_pb2.TelemetryData(
                    vehicle_id=str(doc.get("vehicle_id", "Unknown")),
                    timestamp=str(doc.get("timestamp", "0")),
                    occupancy_status=str(doc.get("occupancy_status", "0")), # E.g., STANDING_ROOM_ONLY
                    route_id=str(doc.get("route_id", ""))
                )
            )
        
        print(f"[gRPC SERVER] Returning {len(records)} binary records via lightning-fast Protobuf.")
        # Package and return massive dataset back via binary
        return transit_pb2.HistoricalResponse(records=records)

def serve():
    # Spin up the gRPC Server bound to port 50051
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    transit_pb2_grpc.add_TransitDataServicer_to_server(TransitDataServicer(), server)
    server.add_insecure_port('[::]:50051')
    print("[*] Transit Data Service: gRPC Server started on port 50051...")
    server.start()
    server.wait_for_termination()

if __name__ == '__main__':
    serve()