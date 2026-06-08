"""
MongoDB connection manager for PDS Dashboard.
Provides a singleton-style connection to the MongoDB database.
"""

import logging
from django.conf import settings

logger = logging.getLogger(__name__)

_mongo_client = None
_mongo_db = None


def get_mongo_client():
    """
    Returns a pymongo MongoClient instance.
    Creates a new connection if one doesn't exist.
    """
    global _mongo_client
    if _mongo_client is None:
        try:
            import pymongo
            _mongo_client = pymongo.MongoClient(
                host=settings.MONGODB_HOST,
                port=settings.MONGODB_PORT,
                serverSelectionTimeoutMS=5000
            )
            # Test connection
            _mongo_client.server_info()
            logger.info("MongoDB connection established successfully.")
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            _mongo_client = None
            raise ConnectionError(f"Cannot connect to MongoDB: {e}")
    return _mongo_client


def get_mongo_db():
    """
    Returns the MongoDB database instance for the PDS dashboard.
    """
    global _mongo_db
    if _mongo_db is None:
        client = get_mongo_client()
        _mongo_db = client[settings.MONGODB_DB_NAME]
    return _mongo_db


def get_collection(collection_name):
    """
    Returns a specific MongoDB collection by name.

    Args:
        collection_name (str): Name of the collection.

    Returns:
        pymongo.collection.Collection: The MongoDB collection.
    """
    db = get_mongo_db()
    return db[collection_name]


def test_connection():
    """
    Tests the MongoDB connection.

    Returns:
        dict: {'status': 'ok'/'error', 'message': str}
    """
    try:
        client = get_mongo_client()
        info = client.server_info()
        return {
            'status': 'ok',
            'message': f"Connected to MongoDB v{info.get('version', 'unknown')}"
        }
    except Exception as e:
        return {
            'status': 'error',
            'message': str(e)
        }
