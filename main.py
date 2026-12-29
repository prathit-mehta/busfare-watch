from contextlib import asynccontextmanager
from datetime import date, datetime, timezone
from pathlib import Path
import sqlite3
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = Path(__import__("os").getenv("DATABASE_PATH", str(BASE_DIR / "busfare.db")))

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA foreign_keys=ON")
    return con

def init_db():
    with connect() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS fare_submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                origin TEXT NOT NULL,
                destination TEXT NOT NULL,
                travel_date TEXT NOT NULL,
                operator TEXT NOT NULL,
                bus_type TEXT NOT NULL,
                departure_time TEXT,
                fare REAL NOT NULL CHECK(fare > 0),
                currency TEXT NOT NULL DEFAULT 'INR',
                source_name TEXT NOT NULL DEFAULT 'RedBus',
                source_url TEXT,
                notes TEXT,
                submitted_at TEXT NOT NULL
            )
        """)
        con.execute("""
            CREATE INDEX IF NOT EXISTS idx_fares_route_date
            ON fare_submissions(origin, destination, travel_date, submitted_at)
        """)

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(title="BusFare Watch", version="0.2.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

class FareSubmission(BaseModel):
    origin: str = Field(min_length=2, max_length=80)
    destination: str = Field(min_length=2, max_length=80)
    travel_date: date
    operator: str = Field(min_length=2, max_length=100)
    bus_type: str = Field(min_length=2, max_length=100)
    departure_time: Optional[str] = Field(default=None, max_length=20)
    fare: float = Field(gt=0, le=100000)
    source_name: str = Field(default="RedBus", min_length=2, max_length=40)
    source_url: Optional[str] = Field(default=None, max_length=500)
    notes: Optional[str] = Field(default=None, max_length=500)

    @field_validator("origin", "destination", "operator", "bus_type", "source_name")
    @classmethod
    def trim_text(cls, value):
        value = " ".join(value.strip().split())
        if not value:
            raise ValueError("This field cannot be blank.")
        return value

    @field_validator("source_url")
    @classmethod
    def validate_url(cls, value):
        if value and not value.startswith(("https://", "http://")):
            raise ValueError("Source URL must begin with http:// or https://")
        return value

@app.get("/")
def home():
    return FileResponse(BASE_DIR / "static" / "index.html")

@app.get("/api/health")
def health():
    return {"status": "ok", "app": "BusFare Watch", "mode": "manual submissions"}

@app.post("/api/fares", status_code=201)
def submit_fare(payload: FareSubmission):
    if payload.origin.casefold() == payload.destination.casefold():
        raise HTTPException(status_code=400, detail="Origin and destination must be different.")
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    data = payload.model_dump()
    data["travel_date"] = data["travel_date"].isoformat()
    with connect() as con:
        cur = con.execute("""
            INSERT INTO fare_submissions
            (origin, destination, travel_date, operator, bus_type, departure_time,
             fare, source_name, source_url, notes, submitted_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data["origin"], data["destination"], data["travel_date"],
            data["operator"], data["bus_type"], data["departure_time"],
            data["fare"], data["source_name"], data["source_url"],
            data["notes"], now
        ))
        row = con.execute("SELECT * FROM fare_submissions WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)

@app.get("/api/fares")
def list_fares(
    origin: Optional[str] = Query(default=None, max_length=80),
    destination: Optional[str] = Query(default=None, max_length=80),
    travel_date: Optional[date] = None,
    limit: int = Query(default=100, ge=1, le=300),
):
    clauses, params = [], []
    if origin:
        clauses.append("origin = ? COLLATE NOCASE")
        params.append(origin.strip())
    if destination:
        clauses.append("destination = ? COLLATE NOCASE")
        params.append(destination.strip())
    if travel_date:
        clauses.append("travel_date = ?")
        params.append(travel_date.isoformat())
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    with connect() as con:
        rows = con.execute(
            f"SELECT * FROM fare_submissions {where} ORDER BY submitted_at DESC LIMIT ?",
            (*params, limit)
        ).fetchall()
    return [dict(row) for row in rows]

@app.get("/api/history")
def fare_history(
    origin: str = Query(min_length=2, max_length=80),
    destination: str = Query(min_length=2, max_length=80),
    travel_date: date = Query(...),
):
    with connect() as con:
        rows = con.execute("""
            SELECT id, operator, bus_type, fare, source_name, submitted_at
            FROM fare_submissions
            WHERE origin = ? COLLATE NOCASE
              AND destination = ? COLLATE NOCASE
              AND travel_date = ?
            ORDER BY submitted_at ASC
        """, (origin.strip(), destination.strip(), travel_date.isoformat())).fetchall()
    return [dict(row) for row in rows]

@app.get("/api/routes")
def routes():
    with connect() as con:
        rows = con.execute("""
            SELECT origin, destination, travel_date, COUNT(*) AS submissions,
                   MIN(fare) AS lowest_fare, MAX(fare) AS highest_fare
            FROM fare_submissions
            GROUP BY origin COLLATE NOCASE, destination COLLATE NOCASE, travel_date
            ORDER BY MAX(submitted_at) DESC
            LIMIT 100
        """).fetchall()
    return [dict(row) for row in rows]
