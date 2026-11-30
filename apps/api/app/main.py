from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import psycopg

from app.auth import AuthContext, authenticate
from app.database import connect
from app.organisations import organisation_router

app = FastAPI(title="ICT Guardian API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(organisation_router)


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
