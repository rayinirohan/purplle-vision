from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Dict, Any
import logging
import uuid
import time
from contextlib import asynccontextmanager

from app.models import IntelligenceEvent
from app.database import get_db, init_db, DBEvent

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB tables on startup
    await init_db()
    yield

app = FastAPI(title="Store Intelligence API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    trace_id = str(uuid.uuid4())
    # Add trace ID to request state
    request.state.trace_id = trace_id
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    response.headers["X-Trace-ID"] = trace_id
    
    logger.info(f"Method: {request.method} Path: {request.url.path} Status: {response.status_code} Time: {process_time:.4f}s Trace: {trace_id}")
    return response

@app.get("/health")
async def health_check():
    return {"status": "ok"}

@app.post("/events/ingest", status_code=202)
async def ingest_events(events: List[IntelligenceEvent], db: AsyncSession = Depends(get_db)):
    """Idempotent batch ingest of events"""
    # For idempotency, we will use an UPSERT (insert on conflict do nothing)
    # However, standard SQLAlchemy async doesn't have a simple cross-DB upsert without dialects
    # For simplicity, we'll try to insert and catch duplicates, or check first.
    
    # Check existing IDs
    event_ids = [e.event_id for e in events]
    result = await db.execute(select(DBEvent.event_id).filter(DBEvent.event_id.in_(event_ids)))
    existing_ids = set(row[0] for row in result.all())
    
    new_events = [e for e in events if e.event_id not in existing_ids]
    
    if not new_events:
        return {"status": "success", "inserted": 0, "message": "All events already exist"}
        
    db_events = [
        DBEvent(
            event_id=e.event_id,
            timestamp=e.timestamp,
            camera_id=e.camera_id,
            person_id=e.person_id,
            event_type=e.event_type.value,
            metadata_payload=e.metadata.model_dump()
        ) for e in new_events
    ]
    
    db.add_all(db_events)
    await db.commit()
    
    # Broadcast to dashboard
    import asyncio
    asyncio.create_task(emit_to_dashboard(new_events))
    
    return {"status": "success", "inserted": len(new_events)}

@app.get("/stores/{store_id}/metrics")
async def get_metrics(store_id: str, db: AsyncSession = Depends(get_db)):
    """Get real-time metrics for a store"""
    # Simple count of unique visitors today (mocked logic for now)
    result = await db.execute(select(func.count(func.distinct(DBEvent.person_id))))
    total_visitors = result.scalar() or 0
    
    return {
        "store_id": store_id,
        "total_visitors": total_visitors,
        "active_alerts": 0, # Placeholder
        "conversion_rate": 0.0 # Placeholder
    }

from app.funnel import router as funnel_router
from app.heatmap import router as heatmap_router
from app.anomalies import router as anomalies_router
from app.websocket import router as websocket_router, emit_to_dashboard

app.include_router(funnel_router)
app.include_router(heatmap_router)
app.include_router(anomalies_router)
app.include_router(websocket_router)
