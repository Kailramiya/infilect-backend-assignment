from sqlalchemy import (
    Column, Integer, Boolean, Date, DateTime, ForeignKey, UniqueConstraint
)
from sqlalchemy.sql import func
from app.database import Base


class PermanentJourneyPlan(Base):
    __tablename__ = "permanent_journey_plans"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False)
    date = Column(Date, nullable=True)
    is_active = Column(Boolean, default=True)
    created_on = Column(DateTime, server_default=func.now())
    modified_on = Column(DateTime, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("user_id", "store_id", "date", name="uq_user_store_date"),
    )
