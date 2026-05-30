import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy import Column, String, DateTime, JSON, Float, Integer
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./store_intelligence.db")

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

Base = declarative_base()

class DBEvent(Base):
    __tablename__ = "events"
    
    event_id = Column(String, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), index=True)
    camera_id = Column(String, index=True)
    person_id = Column(String, index=True)
    event_type = Column(String, index=True)
    metadata_payload = Column(JSON) # Using JSON to store metadata

class DBTransaction(Base):
    __tablename__ = "transactions"
    
    transaction_id = Column(String, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), index=True)
    amount = Column(Float)
    items = Column(Integer)
    zone_id = Column(String, index=True)

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
