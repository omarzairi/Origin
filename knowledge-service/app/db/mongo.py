from functools import lru_cache

from pymongo import MongoClient
from pymongo.database import Database

from app.config import settings


@lru_cache(maxsize=1)
def get_client() -> MongoClient:
    return MongoClient(settings.mongo_url)


def get_database() -> Database:
    """Return the knowledge-service Mongo database."""
    return get_client()["origin_knowledge"]
