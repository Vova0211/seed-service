from time import perf_counter
from fastapi import FastAPI, Request, Response, HTTPException
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from redis_fastapi import AsyncRedisDep, FastAPIRedis

from config import LATENCY, REQUESTS, AlertmanagerWebHook, logger, settings
from database.messages_db import MessagesDB
from database.utils import Message



app = FastAPI()
FastAPIRedis(app).lifespan()
database = MessagesDB(settings.database_url)

@app.middleware("http")
async def observe_requests(request: Request, call_next):
    start = perf_counter()
    response = await call_next(request)
    duration = perf_counter() - start
    REQUESTS.labels(request.method, request.url.path, response.status_code).inc()
    LATENCY.labels(request.method, request.url.path).observe(duration)

    logger.info(
        "http_request",
        method=request.method,
        path=request.url.path,
        status=response.status_code,
    )
    return response


@app.get("/")
def read_root():
    return {"message": settings.greeting}


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    status = database.check_conn()
    if not status.get('ok'):
        logger.warn('Database is not available')
        raise HTTPException(status_code=503, detail="Database is not available")

    return { "status": "available" }


@app.get("/messages")
def list_messages():
    return database.get_all_messages()


@app.post("/messages")
def add_message(message: Message):
    database.add_message(message)

    return {"ok": True}


@app.get('/redis-check')
async def redis_check(redis: AsyncRedisDep):
    result = await redis.ping()
    if not result:
        raise HTTPException(status_code=503, detail="Redis not working")
    return { "redis_status": result }


@app.get("/metrics")
def methrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/alerts/webhook")
def alert_webhook(payload: AlertmanagerWebHook):
    for alert in payload.alerts:
        logger.warn(
            "alert_receiving",
            alertname=alert.labels.get("alertname"),
            severity=alert.labels.get("severity"),
            status=alert.status,
            summary=alert.annotations.get("summary")
        )

    return { "received": len(payload.alerts) }