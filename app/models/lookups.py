from sqlalchemy import Column, Integer, String
from app.database import Base


class StoreBrand(Base):
    __tablename__ = "store_brands"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), unique=True, nullable=False)


class StoreType(Base):
    __tablename__ = "store_types"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), unique=True, nullable=False)


class City(Base):
    __tablename__ = "cities"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), unique=True, nullable=False)


class State(Base):
    __tablename__ = "states"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), unique=True, nullable=False)


class Country(Base):
    __tablename__ = "countries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), unique=True, nullable=False)


class Region(Base):
    __tablename__ = "regions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), unique=True, nullable=False)


# Map field names from CSV to their lookup model classes
LOOKUP_MODELS = {
    "store_brand": StoreBrand,
    "store_type": StoreType,
    "city": City,
    "state": State,
    "country": Country,
    "region": Region,
}
