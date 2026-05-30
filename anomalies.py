from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db, DBEvent
from typing import List

router = APIRouter()

@router.get("/stores/{store_id}/anomalies")
async def get_anomalies(store_id: str, db: AsyncSession = Depends(get_db)):
    """Detect anomalies (e.g., dwell_time_exceeded events)"""
    
    # Simple anomaly: any dwell_time_exceeded events
    stmt = select(DBEvent).where(DBEvent.event_type == 'dwell_time_exceeded').order_by(DBEvent.timestamp.desc()).limit(10)
    
    result = await db.execute(stmt)
    events = result.scalars().all()
    
    anomalies = []
    for evt in events:
        anomalies.append({
            "event_id": evt.event_id,
            "person_id": evt.person_id,
            "timestamp": evt.timestamp,
            "details": f"Dwell time exceeded in {evt.metadata_payload.get('zone_id', 'unknown zone')} "
                       f"({evt.metadata_payload.get('dwell_time_seconds', 0)} seconds)"
        })
        
    return {
        "store_id": store_id,
        "anomalies": anomalies
    }
