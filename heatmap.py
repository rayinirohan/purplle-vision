from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.database import get_db, DBEvent

router = APIRouter()

@router.get("/stores/{store_id}/heatmap")
async def get_heatmap(store_id: str, db: AsyncSession = Depends(get_db)):
    """Generate a heatmap of zone activity based on events"""
    
    # We count zone_entered events per zone
    stmt = (
        select(
            DBEvent.metadata_payload['zone_id'].astext.label('zone_id'),
            func.count().label('visits')
        )
        .where(DBEvent.event_type == 'zone_entered')
        .group_by(DBEvent.metadata_payload['zone_id'].astext)
    )
    
    result = await db.execute(stmt)
    rows = result.all()
    
    heatmap_data = {row.zone_id: row.visits for row in rows if row.zone_id}
    
    return {
        "store_id": store_id,
        "heatmap": heatmap_data
    }
