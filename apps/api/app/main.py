from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import psycopg
from collections import defaultdict, deque
from time import monotonic

from app.auth import AuthContext, authenticate
from app.database import connect
from app.organisations import organisation_router
from app.devices import device_router
from app.dashboard import dashboard_router
from app.monitoring import monitoring_router
from app.agents import agents_router
from app.alerts import alerts_router
from app.tickets import tickets_router

app = FastAPI(title="ICT Guardian API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

RATE_LIMIT_WINDOW_SECONDS = 60
RATE_LIMIT_MAX_REQUESTS = 300
rate_limit_requests: dict[str, deque[float]] = defaultdict(deque)


@app.middleware("http")
async def security_and_rate_limit(request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    now = monotonic()
    requests = rate_limit_requests[client_ip]
    while requests and now - requests[0] > RATE_LIMIT_WINDOW_SECONDS:
        requests.popleft()
    if len(requests) >= RATE_LIMIT_MAX_REQUESTS:
        raise HTTPException(status_code=429, detail="Too many requests")
    requests.append(now)

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response

app.include_router(organisation_router)
app.include_router(device_router)
app.include_router(dashboard_router)
app.include_router(monitoring_router)
app.include_router(agents_router)
app.include_router(alerts_router)
app.include_router(tickets_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
def ready() -> dict[str, str]:
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute("select 1")
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return {"status": "ready"}


@app.get("/api/me")
def me(auth: AuthContext = Depends(authenticate)) -> dict[str, str]:
    return {"user_id": auth.user_id}
