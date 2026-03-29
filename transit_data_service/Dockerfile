FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Expose the gRPC port
EXPOSE 50051

# Since there are two scripts (main.py and grpc_server.py), we'll use a shell script or supervisor to run both 
# Or we can just run grpc_server.py and main.py in the background using a shell command
CMD ["sh", "-c", "python main.py & python grpc_server.py"]