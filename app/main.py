# app/main.py
from fastapi import FastAPI, Request, Header, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
import hmac, hashlib, uuid, time
from app.config import DATABASE_URL, WEBHOOK_SECRET
from app.models import get_db, init_db
from app.storage import save_message
from app.logging_utils import log_event
from app.metrics import webhook_results, show_metrics

app = FastAPI()

db = get_db(DATABASE_URL)
init_db(db)

@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    start = time.time()
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id

    response = await call_next(request)

    latency = int((time.time() - start) * 1000)

    log_event(
        level="INFO",
        request_id=request_id,
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        latency_ms=latency
    )
    return response


class WebhookMessage(BaseModel):
    message_id: str = Field(..., min_length=1)
    from_: str = Field(..., alias="from")
    to: str = Field(...,alias="to")
    ts: str
    text: str | None = Field(None, max_length=4096)

def verify_signature(secret: str, body: bytes, signature: str):
    expected = hmac.new(
        secret.encode(),
        body,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


@app.post("/webhook")
async def webhook(
    request: Request,
    x_signature: str = Header(None)
):
    raw = await request.body()
    request_id = request.state.request_id  

    if not WEBHOOK_SECRET or not x_signature:
        webhook_results["invalid_signature"] += 1
        log_event(
            level="ERROR",
            request_id=request_id,
            method="POST",
            path="/webhook",
            status=401,
            result="invalid_signature"
        )
        raise HTTPException(status_code=401, detail="invalid signature")

    if not verify_signature(WEBHOOK_SECRET, raw, x_signature):
        log_event(
            level="ERROR",
            request_id=request_id,
            method="POST",
            path="/webhook",
            status=401,
            result="invalid_signature"
        )
        webhook_results["invalid_signature"] += 1
        raise HTTPException(status_code=401, detail="invalid signature")

    try:
        payload = WebhookMessage.model_validate_json(raw)
    except Exception:
        webhook_results["validation_error"] += 1
        log_event(
            level="ERROR",
            request_id=request_id,
            method="POST",
            path="/webhook",
            status=422,
            result="validation_error"
        )
        raise

    result = save_message(db, payload.model_dump(by_alias=True))
    webhook_results[result] += 1

    log_event(
        level="INFO",
        request_id=request_id,
        method="POST",
        path="/webhook",
        status=200,
        message_id=payload.message_id,
        dup=(result == "duplicate"),
        result=result
    )

    return {"status": "ok"}

@app.get("/messages")
def list_messages(
    limit: int = 50,
    offset: int = 0,
    from_: str | None = None,
    since: str | None = None,
    q: str | None = None
):
    limit = max(1, min(limit, 100))
    offset = max(0, offset)

    clauses = []
    params = []

    if from_:
        from_ = from_.strip()
        from_ = "+"+from_
        clauses.append("from_msisdn = ?")
        params.append(from_)
        # print(from_)
    if since:
        clauses.append("ts >= ?")
        params.append(since)
    if q:
        clauses.append("text LIKE ?")
        params.append(f"%{q.lower()}%")

    where = "WHERE " + " AND ".join(clauses) if clauses else ""

    total = db.execute(
        f"SELECT COUNT(*) FROM messages {where}",
        params
    ).fetchone()[0]

    # print(total)

    rows = db.execute(
        f"""SELECT * FROM messages {where}
        ORDER BY ts ASC, message_id ASC
        LIMIT ? OFFSET ?""",
        params + [limit, offset]
    ).fetchall()

    # print(rows)

    return {
        "data": [dict(r) for r in rows],
        "total": total,
        "limit": limit,
        "offset": offset
    }

@app.get("/stats")
def stats():
    total = db.execute("SELECT COUNT(*) FROM messages").fetchone()[0]

    senders = db.execute("""
        SELECT from_msisdn as sender, COUNT(*) as count
        FROM messages
        GROUP BY from_msisdn
        ORDER BY count DESC
        LIMIT 10
    """).fetchall()

    first = db.execute("SELECT MIN(ts) FROM messages").fetchone()[0]
    last = db.execute("SELECT MAX(ts) FROM messages").fetchone()[0]

    return {
        "total_messages": total,
        "senders_count": len(senders),
        "messages_per_sender": [
            {"from": r["sender"], "count": r["count"]}
            for r in senders
        ],
        "first_message_ts": first,
        "last_message_ts": last
    }

@app.get("/health/live")
def live():
    return {"status": "ok"}

@app.get("/health/ready")
def ready():
    if not WEBHOOK_SECRET:
        raise HTTPException(status_code=503)
    try:
        db.execute("SELECT 1")
    except Exception:
        raise HTTPException(status_code=503)
    return {"status": "ok"}

@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    return show_metrics()
