"""Shared declarative base for ORM models."""

from sqlalchemy.orm import DeclarativeBase

from service_marketplace.db.metadata import metadata


class Base(DeclarativeBase):
    metadata = metadata
