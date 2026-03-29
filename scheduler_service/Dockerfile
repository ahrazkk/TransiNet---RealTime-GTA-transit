FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# It only runs a mocked script periodically right now but let's just make it run main.py
CMD ["python", "main.py"]