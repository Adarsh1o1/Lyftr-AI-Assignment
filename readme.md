# Lyftr AI — Backend Assignment  
Containerized Webhook API (FastAPI + SQLite)

This project implements a production-style webhook ingestion service using **FastAPI**, **SQLite**, and **Docker**, following all requirements specified in the Lyftr AI Backend Assignment.

---

## Features

- Exactly-once webhook ingestion (idempotent)
- HMAC-SHA256 signature verification
- SQLite persistence
- Pagination & filtering for messages
- Free-text search (`find_` / `q`) in messages
- Analytics endpoint (`/stats`)
- Health checks (`/health/live`, `/health/ready`)
- Prometheus-style metrics (`/metrics`)
- Structured JSON logs (one JSON object per line)
- Docker & Docker Compose setup
- Environment-based configuration (12-factor)

---

## Tech Stack

- Python
- FastAPI
- SQLite
- Docker / Docker Compose

---

## Project Structure
- /app main.py
-  models.py
-  storage.py
-  logging_utils.py
-  metrics.py
-  config.py
- Dockerfile
- docker-compose.yml
- Makefile
- README.md

## Configuration

- DATABASE_URL=sqlite:////data/app.db
- WEBHOOK_SECRET=testsecret

## Running the Application
# To run the container
- make up → docker compose up -d --build
The service will be available at:
    http://localhost:8000
    
# To shut down
- make down → docker compose down -v

# To check logs
- make logs → docker compose logs -f api

## Urls

# For Health checks

- curl -sf http://localhost:8000/health/live 
- curl -sf http://localhost:8000/health/ready

# For Webhook + valid Signature

- BODY='{"message_id":"m4","from":"+918447787260","to":"+919664232332","ts":"2026-01-15T16:24:34Z","text":"Hello from Adarsh"}'
  SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "testsecret" | awk '{print $2}')
  curl -s -o /dev/null -w "%{http_code}" -H "Content-Type: application/json" -H "X-Signature: $SIG" -d "$BODY" http://localhost:8000/webhook

## For messeges, filters and pagination

# Basic list
 curl -s "http://localhost:8000/messages" | jq .

# limit+offset
 curl -s "http://localhost:8000/messages?limit=2&offset=0" | jq '.data | length'

# filter by from_=  IMPORTANT TO NOTE: I have used "from_" not "from" in the request due to reserved keyword in python creating conflicts. For safer side please use "http://localhost:8000/messages?from_=+919876543210"
 curl -s "http://localhost:8000/messages?from_=+919876543210" | jq .

# filter by since= and q=
 curl -s "http://localhost:8000/messages?since=2025-01-15T09:30:00Z" | jq .

 curl -s "http://localhost:8000/messages?q=Hello" | jq .


# For stats
 curl -s "http://localhost:8000/stats" | jq .

# For metrics
 curl -s "http://localhost:8000/metrics" | head

# For logs
 docker compose logs api | head -n 20

# To shutdown
 make down

# Thank you# Lyftr-AI-Assignment
