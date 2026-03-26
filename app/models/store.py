from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, ForeignKey
)
from sqlalchemy.sql import func
from app.database import Base


class Store(Base):
    __tablename__ = "stores"

    id = Column(Integer, primary_key=True, autoincrement=True)
    store_id = Column(String(255), nullable=False, unique=True)
    store_external_id = Column(String(255), default="")
    name = Column(String(255), nullable=False)
    title = Column(String(255), nullable=False)
    store_brand_id = Column(Integer, ForeignKey("store_brands.id", ondelete="SET NULL"), nullable=True)
    store_type_id = Column(Integer, ForeignKey("store_types.id", ondelete="SET NULL"), nullable=True)
    city_id = Column(Integer, ForeignKey("cities.id", ondelete="SET NULL"), nullable=True)
    state_id = Column(Integer, ForeignKey("states.id", ondelete="SET NULL"), nullable=True)
    country_id = Column(Integer, ForeignKey("countries.id", ondelete="SET NULL"), nullable=True)
    region_id = Column(Integer, ForeignKey("regions.id", ondelete="SET NULL"), nullable=True)
    latitude = Column(Float, default=0.0)
    longitude = Column(Float, default=0.0)
    is_active = Column(Boolean, default=True)
    created_on = Column(DateTime, server_default=func.now())
    modified_on = Column(DateTime, server_default=func.now(), onupdate=func.now())
