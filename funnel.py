from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.database import get_db, DBEvent
from collections import defaultdict

router = APIRouter()

@router.get("/stores/{store_id}/funnel")
async def get_funnel(store_id: str, db: AsyncSession = Depends(get_db)):
    """Calculate the conversion funnel"""
    # 1. Total visitors (Entered store)
    stmt1 = select(func.count(func.distinct(DBEvent.person_id))).where(DBEvent.event_type == 'person_entered')
    res1 = await db.execute(stmt1)
    entered = res1.scalar() or 0
    
    # 2. Engaged (Entered any specific zone like Makeup, Skincare, etc.)
    # Exclude entrance/billing zones for 'engaged'
    stmt2 = select(func.count(func.distinct(DBEvent.person_id))).where(
        DBEvent.event_type == 'zone_entered',
        ~DBEvent.metadata_payload['zone_id'].astext.in_(['ZONE_ENTRY', 'ZONE_BILLING'])
    )
    res2 = await db.execute(stmt2)
    engaged = res2.scalar() or 0
    
    # 3. Reached Checkout (Entered ZONE_BILLING)
    stmt3 = select(func.count(func.distinct(DBEvent.person_id))).where(
        DBEvent.event_type == 'zone_entered',
        DBEvent.metadata_payload['zone_id'].astext == 'ZONE_BILLING'
    )
    res3 = await db.execute(stmt3)
    checkout = res3.scalar() or 0
    
    return {
        "store_id": store_id,
        "funnel": [
            {"stage": "Entered Store", "count": entered},
            {"stage": "Engaged with Zones", "count": engaged},
            {"stage": "Reached Checkout", "count": checkout}
        ]
    }
