import asyncio
import logging
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

logger = logging.getLogger(__name__)

client: Optional[AsyncIOMotorClient] = None
db = None


async def connect_to_mongo():
    """Create the MongoDB client. The connection itself is lazy and bounded by timeouts."""
    global client, db
    if client is not None:
        return db
    try:
        client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
            socketTimeoutMS=10000,
            maxPoolSize=10,
        )
        db = client[settings.DATABASE_NAME]
        logger.info("MongoDB client initialised")
        return db
    except Exception as exc:
        logger.error("MongoDB configuration error: %s", type(exc).__name__)
        client = None
        db = None
        return None


async def close_mongo_connection():
    """Close MongoDB client."""
    global client, db
    if client is not None:
        client.close()
        client = None
        db = None
        logger.info("MongoDB client closed")


async def ping_database(timeout: float = 3.0) -> bool:
    """Return True when MongoDB answers a ping within the timeout."""
    if client is None:
        return False
    try:
        await asyncio.wait_for(client.admin.command("ping"), timeout=timeout)
        return True
    except Exception as exc:
        logger.warning("MongoDB ping failed: %s", type(exc).__name__)
        return False


def get_database():
    """Get database instance"""
    return db


def get_collection(collection_name: str):
    """Get a MongoDB collection"""
    if db is None:
        return None
    return db[collection_name]
